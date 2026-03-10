import os
import json
from flask import Flask, render_template, request, jsonify, redirect, url_for, send_from_directory
from werkzeug.utils import secure_filename
from config import Config
from models import db, Document, ChatMessage, Note, Quiz, QuizAttempt, Flashcard, Report
from services.document_processor import process_document
from services.embedding_service import build_document_index, search_similar
from services.ai_service import (
    chat_with_document, generate_summary, generate_quiz,
    generate_flashcards, generate_report, generate_mindmap,
    generate_video_script, generate_podcast_script
)
from services.media_service import generate_podcast_audio, generate_video_file
from services.veo_service import generate_veo_video
from services.analytics_service import calculate_quiz_score, detect_weak_areas, get_overall_analytics


app = Flask(__name__)
app.config.from_object(Config)

MEDIA_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'generated_media')

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['FAISS_INDEX_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.root_path, 'instance'), exist_ok=True)
os.makedirs(MEDIA_FOLDER, exist_ok=True)

db.init_app(app)

with app.app_context():
    db.create_all()


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


# ── Page Routes ──────────────────────────────────────────────────────────────

@app.route('/')
def landing():
    return render_template('landing.html')


@app.route('/dashboard')
def dashboard():
    documents = Document.query.order_by(Document.uploaded_at.desc()).limit(6).all()
    recent_items = []
    quizzes = Quiz.query.order_by(Quiz.created_at.desc()).limit(3).all()
    for q in quizzes:
        recent_items.append({'type': 'QUIZ', 'name': q.title, 'date': q.created_at.strftime('%b %d, %Y')})
    reports = Report.query.order_by(Report.created_at.desc()).limit(3).all()
    for r in reports:
        recent_items.append({'type': 'REPORT', 'name': r.title, 'date': r.created_at.strftime('%b %d, %Y')})
    analytics = get_overall_analytics()
    return render_template('dashboard.html', documents=documents, recent_items=recent_items[:5], analytics=analytics)


@app.route('/chat')
@app.route('/chat/<int:doc_id>')
def chat(doc_id=None):
    documents = Document.query.order_by(Document.uploaded_at.desc()).all()
    current_doc = None
    messages = []
    if doc_id:
        current_doc = Document.query.get(doc_id)
        messages = ChatMessage.query.filter_by(document_id=doc_id).order_by(ChatMessage.created_at).all()
    return render_template('chat.html', documents=documents, current_doc=current_doc, messages=messages)


@app.route('/mindmap')
@app.route('/mindmap/<int:doc_id>')
def mindmap(doc_id=None):
    documents = Document.query.order_by(Document.uploaded_at.desc()).all()
    current_doc = None
    if doc_id:
        current_doc = Document.query.get(doc_id)
    return render_template('mindmap.html', documents=documents, current_doc=current_doc)


@app.route('/studio')
def studio():
    documents = Document.query.order_by(Document.uploaded_at.desc()).all()
    flashcards = Flashcard.query.order_by(Flashcard.created_at.desc()).limit(20).all()
    quizzes = Quiz.query.order_by(Quiz.created_at.desc()).limit(10).all()
    return render_template('studio.html', documents=documents, flashcards=flashcards, quizzes=quizzes)


@app.route('/analytics')
def analytics():
    data = get_overall_analytics()
    return render_template('analytics.html', analytics=data)


@app.route('/reports')
def reports():
    documents = Document.query.order_by(Document.uploaded_at.desc()).all()
    recent_reports = Report.query.order_by(Report.created_at.desc()).limit(10).all()
    return render_template('reports.html', documents=documents, reports=recent_reports)


@app.route('/notes')
def notes():
    all_notes = Note.query.order_by(Note.is_pinned.desc(), Note.updated_at.desc()).all()
    folders = db.session.query(Note.folder, db.func.count(Note.id)).group_by(Note.folder).all()
    return render_template('notes.html', notes=all_notes, folders=folders)


@app.route('/settings')
def settings():
    return render_template('settings.html')


# ── API Routes ───────────────────────────────────────────────────────────────

@app.route('/api/upload', methods=['POST'])
def upload_document():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Allowed: PDF, DOCX, TXT'}), 400

    filename = secure_filename(file.filename)
    file_ext = filename.rsplit('.', 1)[1].lower()
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    # Process document
    text_content, chunks = process_document(filepath, file_ext, Config.CHUNK_SIZE, Config.CHUNK_OVERLAP)

    # Save to database
    doc = Document(
        filename=filename,
        original_filename=file.filename,
        file_type=file_ext,
        file_size=os.path.getsize(filepath),
        text_content=text_content,
        num_chunks=len(chunks)
    )
    db.session.add(doc)
    db.session.commit()

    # Build FAISS index
    if chunks:
        build_document_index(chunks, doc.id, app.config['FAISS_INDEX_FOLDER'])

    return jsonify({'success': True, 'document': doc.to_dict()})


@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.json
    query = data.get('query', '')
    doc_id = data.get('document_id')
    persona = data.get('persona', 'normal')

    if not query:
        return jsonify({'error': 'Query is required'}), 400

    try:
        # Save user message
        user_msg = ChatMessage(document_id=doc_id, role='user', content=query)
        db.session.add(user_msg)
    
        # Get context from FAISS
        context_chunks = []
        if doc_id:
            context_chunks = search_similar(query, doc_id, app.config['FAISS_INDEX_FOLDER'], top_k=5)
    
        # Get AI response
        result = chat_with_document(query, context_chunks, app.config['GROQ_API_KEY'], persona)
    
        # Save assistant message
        assistant_msg = ChatMessage(
            document_id=doc_id,
            role='assistant',
            content=result['response'],
            citations=json.dumps(result['citations'])
        )
        db.session.add(assistant_msg)
        db.session.commit()
    
        return jsonify({
            'response': result['response'],
            'citations': result['citations'],
            'message_id': assistant_msg.id
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Backend error: {str(e)}'}), 500


@app.route('/api/summary', methods=['POST'])
def api_summary():
    data = request.json
    doc_id = data.get('document_id')
    summary_type = data.get('type', 'short')

    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    summary = generate_summary(doc.text_content, app.config['GROQ_API_KEY'], summary_type)
    return jsonify({'summary': summary})


@app.route('/api/quiz/generate', methods=['POST'])
def api_generate_quiz():
    data = request.json
    doc_id = data.get('document_id')
    difficulty = data.get('difficulty', 'medium')
    num_questions = data.get('num_questions', 5)

    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    questions = generate_quiz(doc.text_content, app.config['GROQ_API_KEY'], difficulty, num_questions)

    quiz = Quiz(
        document_id=doc_id,
        title=f"Quiz - {doc.original_filename}",
        difficulty=difficulty,
        questions=json.dumps(questions),
        num_questions=len(questions)
    )
    db.session.add(quiz)
    db.session.commit()

    return jsonify({'quiz': quiz.to_dict()})


@app.route('/api/quiz/submit', methods=['POST'])
def api_submit_quiz():
    data = request.json
    quiz_id = data.get('quiz_id')
    user_answers = data.get('answers', [])
    time_taken = data.get('time_taken', 0)

    quiz = Quiz.query.get(quiz_id)
    if not quiz:
        return jsonify({'error': 'Quiz not found'}), 404

    questions = json.loads(quiz.questions)
    result = calculate_quiz_score(questions, user_answers)
    weak_areas = detect_weak_areas(result['topic_results'])

    attempt = QuizAttempt(
        quiz_id=quiz_id,
        score=result['score'],
        total_questions=result['total'],
        correct_answers=result['correct'],
        answers=json.dumps(result['detailed_answers']),
        time_taken=time_taken
    )
    db.session.add(attempt)
    db.session.commit()

    return jsonify({
        'score': result['score'],
        'correct': result['correct'],
        'total': result['total'],
        'weak_areas': weak_areas,
        'detailed_answers': result['detailed_answers']
    })


@app.route('/api/flashcards', methods=['POST'])
def api_generate_flashcards():
    data = request.json
    doc_id = data.get('document_id')
    num_cards = data.get('num_cards', 10)

    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    cards = generate_flashcards(doc.text_content, app.config['GROQ_API_KEY'], num_cards)

    saved_cards = []
    for card in cards:
        fc = Flashcard(
            document_id=doc_id,
            question=card.get('question', ''),
            answer=card.get('answer', ''),
            topic=card.get('topic', 'General')
        )
        db.session.add(fc)
        saved_cards.append(fc)
    db.session.commit()

    return jsonify({'flashcards': [c.to_dict() for c in saved_cards]})


@app.route('/api/reports/generate', methods=['POST'])
def api_generate_report():
    data = request.json
    doc_id = data.get('document_id')
    report_type = data.get('report_type', 'summary')

    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    type_titles = {
        'summary': 'Executive Summary',
        'study_guide': 'Study Guide',
        'lit_review': 'Literature Review',
        'research_brief': 'Research Brief'
    }

    content = generate_report(doc.text_content, app.config['GROQ_API_KEY'], report_type)

    report = Report(
        document_id=doc_id,
        title=f"{type_titles.get(report_type, 'Report')} - {doc.original_filename}",
        report_type=report_type,
        content=content
    )
    db.session.add(report)
    db.session.commit()

    return jsonify({'report': report.to_dict()})


@app.route('/api/notes', methods=['GET'])
def api_get_notes():
    notes_list = Note.query.order_by(Note.is_pinned.desc(), Note.updated_at.desc()).all()
    return jsonify({'notes': [n.to_dict() for n in notes_list]})


@app.route('/api/notes', methods=['POST'])
def api_create_note():
    data = request.json
    note = Note(
        title=data.get('title', 'Untitled Note'),
        content=data.get('content', ''),
        folder=data.get('folder', 'General'),
        tags=json.dumps(data.get('tags', [])),
        is_pinned=data.get('is_pinned', False)
    )
    db.session.add(note)
    db.session.commit()
    return jsonify({'note': note.to_dict()})


@app.route('/api/notes/<int:note_id>', methods=['PUT'])
def api_update_note(note_id):
    note = Note.query.get(note_id)
    if not note:
        return jsonify({'error': 'Note not found'}), 404

    data = request.json
    note.title = data.get('title', note.title)
    note.content = data.get('content', note.content)
    note.folder = data.get('folder', note.folder)
    if 'tags' in data:
        note.tags = json.dumps(data['tags'])
    if 'is_pinned' in data:
        note.is_pinned = data['is_pinned']
    db.session.commit()
    return jsonify({'note': note.to_dict()})


@app.route('/api/notes/<int:note_id>', methods=['DELETE'])
def api_delete_note(note_id):
    note = Note.query.get(note_id)
    if not note:
        return jsonify({'error': 'Note not found'}), 404
    db.session.delete(note)
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/analytics', methods=['GET'])
def api_analytics():
    data = get_overall_analytics()
    return jsonify(data)


@app.route('/api/mindmap', methods=['POST'])
def api_mindmap():
    data = request.json
    doc_id = data.get('document_id')

    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    mindmap_data = generate_mindmap(doc.text_content, app.config['GROQ_API_KEY'])
    return jsonify({'mindmap': mindmap_data})


@app.route('/api/video', methods=['POST'])
def api_generate_video():
    data = request.json
    doc_id = data.get('document_id')
    style = data.get('style', 'educational')

    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    # Step 1: Generate video script with AI
    video_data = generate_video_script(doc.text_content, app.config['GROQ_API_KEY'], style)

    # Step 2: Generate actual MP4 video file
    try:
        video_filename = None
        if app.config.get('GEMINI_API_KEY'):
            try:
                # Try Veo 3 for video generation
                video_filename = generate_veo_video(video_data, MEDIA_FOLDER, app.config['GEMINI_API_KEY'])
            except Exception as veo_err:
                print(f"Veo 3 failed, falling back to MoviePy: {veo_err}")
                
        if not video_filename:
            # Fallback to MoviePy if Veo skipped or failed
            video_filename = generate_video_file(video_data, MEDIA_FOLDER)
            
        return jsonify({
            'video': video_data,
            'media_url': f'/media/{video_filename}',
            'filename': video_filename
        })
    except Exception as e:
        return jsonify({'video': video_data, 'error': f'Video file generation failed: {str(e)}'})


@app.route('/api/podcast', methods=['POST'])
def api_generate_podcast():
    data = request.json
    doc_id = data.get('document_id')
    format_type = data.get('format', 'solo')

    doc = Document.query.get(doc_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    # Step 1: Generate podcast script with AI
    podcast_data = generate_podcast_script(doc.text_content, app.config['GROQ_API_KEY'], format_type)

    # Step 2: Generate actual MP3 audio file
    try:
        audio_filename = generate_podcast_audio(podcast_data, MEDIA_FOLDER)
        return jsonify({
            'podcast': podcast_data,
            'media_url': f'/media/{audio_filename}',
            'filename': audio_filename
        })
    except Exception as e:
        return jsonify({'podcast': podcast_data, 'error': f'Audio generation failed: {str(e)}'})


@app.route('/media/<path:filename>')
def serve_media(filename):
    return send_from_directory(MEDIA_FOLDER, filename)


@app.route('/api/documents', methods=['GET'])
def api_documents():
    docs = Document.query.order_by(Document.uploaded_at.desc()).all()
    return jsonify({'documents': [d.to_dict() for d in docs]})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=False)
