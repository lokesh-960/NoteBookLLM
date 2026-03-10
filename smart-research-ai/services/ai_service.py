import json
import os

_client = None


def _init_groq(api_key: str):
    """Initialize Groq client."""
    global _client
    if _client is None and api_key:
        try:
            from groq import Groq
            _client = Groq(api_key=api_key)
        except Exception as e:
            print(f"Warning: Could not initialize Groq: {e}")


def _call_llm(prompt: str, api_key: str) -> str:
    """Call Groq API with a prompt."""
    _init_groq(api_key)
    if _client is None:
        return "[AI service unavailable. Please set GROQ_API_KEY environment variable.]"
    try:
        chat_completion = _client.chat.completions.create(
            messages=[
                {"role": "user", "content": prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=4096,
        )
        return chat_completion.choices[0].message.content
    except Exception as e:
        return f"[Error from AI: {str(e)}]"


def chat_with_document(query: str, context_chunks: list, api_key: str, persona: str = 'normal') -> dict:
    """RAG-based chat: answer questions using document context."""
    context = '\n\n'.join([f"[Source {i+1}]: {chunk['chunk']}" for i, chunk in enumerate(context_chunks)])

    persona_instructions = {
        'normal': 'Respond in a clear, professional academic tone.',
        'tutor': 'Respond like a friendly tutor explaining to a student. Use simple language and examples.',
        'professor': 'Respond like a strict professor. Be precise, formal, and thorough.'
    }
    persona_style = persona_instructions.get(persona, persona_instructions['normal'])

    prompt = f"""You are a research AI assistant. {persona_style}

Answer the following question based ONLY on the provided source material.
Keep your answer CONCISE — maximum 2-3 sentences.
Format your answer as a normal, friendly chat message without asterisks, markdown headers, or raw source citations like [Source 1]. Just tell the user the answer directly.
If the answer cannot be found in the sources, say so clearly in one line.

SOURCES:
{context}

QUESTION: {query}

Answer:"""

    # First, let the Google ADK Media Agent see if this is a video/audio request
    agent_prompt = f"The user asked: '{query}'. The document text to use is:\n\n{context}\n\nIf the user is asking to create a video or an audio podcast, use your tools to do it and return a success message. If they are just asking a question, reply with exactly 'NO_MEDIA_REQUEST'."
    try:
        from services.agent_service import run_media_agent
        agent_response = run_media_agent(agent_prompt)
        if agent_response and "NO_MEDIA_REQUEST" not in agent_response:
            return {
                'response': f"🤖 Media Agent Response:\n\n{agent_response}\n\n*Media files are available in the generated_media folder.*",
                'citations': []
            }
    except Exception as e:
        print(f"ADK Agent Error: {e}")

    # Not a media request, do normal Groq RAG
    response_text = _call_llm(prompt, api_key)

    citations = []
    for i, chunk in enumerate(context_chunks):
        if f"[Source {i+1}]" in response_text:
            citations.append({
                'source_num': i + 1,
                'text': chunk['chunk'][:150] + '...',
                'chunk_index': chunk.get('chunk_index', i)
            })

    return {
        'response': response_text,
        'citations': citations
    }


def generate_summary(text: str, api_key: str, summary_type: str = 'short') -> str:
    """Generate a summary of the text."""
    length_instruction = 'in 3-5 sentences' if summary_type == 'short' else 'in a detailed, comprehensive manner with key sections'

    prompt = f"""Summarize the following academic text {length_instruction}. 
Focus on key findings, methodologies, and conclusions.

TEXT:
{text[:8000]}

SUMMARY:"""

    return _call_llm(prompt, api_key)


def generate_quiz(text: str, api_key: str, difficulty: str = 'medium', num_questions: int = 5) -> list:
    """Generate MCQ quiz from text content."""
    prompt = f"""Generate {num_questions} multiple-choice questions from the following text.
Difficulty level: {difficulty}

TEXT:
{text[:6000]}

Return the response as a valid JSON array with this exact format:
[
  {{
    "question": "Question text here?",
    "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
    "correct_answer": "A",
    "topic": "Topic name",
    "explanation": "Brief explanation of the correct answer"
  }}
]

JSON ARRAY:"""

    response = _call_llm(prompt, api_key)

    try:
        # Extract JSON from response
        json_start = response.find('[')
        json_end = response.rfind(']') + 1
        if json_start >= 0 and json_end > json_start:
            questions = json.loads(response[json_start:json_end])
            return questions
    except json.JSONDecodeError:
        pass

    # Fallback: return sample questions
    return [{
        'question': 'Could not generate quiz. Please check your API key and try again.',
        'options': ['A) N/A', 'B) N/A', 'C) N/A', 'D) N/A'],
        'correct_answer': 'A',
        'topic': 'General',
        'explanation': 'Quiz generation requires a valid AI API key.'
    }]


def generate_flashcards(text: str, api_key: str, num_cards: int = 10) -> list:
    """Generate flashcards from text content."""
    prompt = f"""Generate {num_cards} flashcards from the following academic text.
Each flashcard should have a question on the front and a concise answer on the back.

TEXT:
{text[:6000]}

Return as a valid JSON array:
[
  {{
    "question": "What is...?",
    "answer": "It is...",
    "topic": "Topic name"
  }}
]

JSON ARRAY:"""

    response = _call_llm(prompt, api_key)

    try:
        json_start = response.find('[')
        json_end = response.rfind(']') + 1
        if json_start >= 0 and json_end > json_start:
            cards = json.loads(response[json_start:json_end])
            return cards
    except json.JSONDecodeError:
        pass

    return [{'question': 'Flashcard generation failed', 'answer': 'Check API key', 'topic': 'Error'}]


def generate_report(text: str, api_key: str, report_type: str = 'summary') -> str:
    """Generate a research report from text."""
    type_instructions = {
        'summary': 'Create an executive summary highlighting key findings, methodology, and conclusions.',
        'study_guide': 'Create a comprehensive study guide organized by topics with key concepts, definitions, and important points.',
        'lit_review': 'Create a critical literature review analyzing the sources, methodologies, and contributions.',
        'research_brief': 'Create a concise research brief with data-driven insights, key metrics, and trends.'
    }

    instruction = type_instructions.get(report_type, type_instructions['summary'])

    prompt = f"""{instruction}

Based on the following text:

{text[:8000]}

Format the report with clear headings, bullet points, and structured sections:"""

    return _call_llm(prompt, api_key)


def generate_mindmap(text: str, api_key: str) -> dict:
    """Generate a mind map structure from text content."""
    prompt = f"""Analyze the following text and create a mind map structure.
Extract the main topic and 4-6 key concepts/themes. For each key concept, provide 2-4 sub-points.

TEXT:
{text[:6000]}

Return as a valid JSON object with this exact format:
{{
  "central_topic": "Main topic title",
  "branches": [
    {{
      "title": "Key Concept 1",
      "description": "Brief description",
      "sub_nodes": ["Sub-point 1", "Sub-point 2", "Sub-point 3"]
    }}
  ]
}}

JSON OBJECT:"""

    response = _call_llm(prompt, api_key)

    try:
        json_start = response.find('{')
        json_end = response.rfind('}') + 1
        if json_start >= 0 and json_end > json_start:
            mindmap = json.loads(response[json_start:json_end])
            return mindmap
    except json.JSONDecodeError:
        pass

    return {
        'central_topic': 'Document',
        'branches': [
            {'title': 'Could not generate mind map', 'description': 'Check API key', 'sub_nodes': []}
        ]
    }


def generate_video_script(text: str, api_key: str, style: str = 'educational') -> dict:
    """Generate a video script from text content."""
    style_instructions = {
        'educational': 'Create an educational explainer video script with clear narration, visual cues, and key takeaways.',
        'presentation': 'Create a professional presentation-style video script with slide descriptions and talking points.',
        'storytelling': 'Create a narrative-style video script that tells the story of the research in an engaging way.'
    }
    instruction = style_instructions.get(style, style_instructions['educational'])

    prompt = f"""{instruction}

Based on the following text:
{text[:6000]}

Return as a valid JSON object with this exact format:
{{
  "title": "Video Title",
  "duration_estimate": "5-7 minutes",
  "scenes": [
    {{
      "scene_number": 1,
      "title": "Scene title",
      "narration": "What the narrator says...",
      "visual_description": "What appears on screen...",
      "duration": "30 seconds"
    }}
  ],
  "key_takeaways": ["Takeaway 1", "Takeaway 2", "Takeaway 3"]
}}

JSON OBJECT:"""

    response = _call_llm(prompt, api_key)

    try:
        json_start = response.find('{')
        json_end = response.rfind('}') + 1
        if json_start >= 0 and json_end > json_start:
            video_data = json.loads(response[json_start:json_end])
            return video_data
    except json.JSONDecodeError:
        pass

    return {
        'title': 'Video Script',
        'duration_estimate': 'N/A',
        'scenes': [{'scene_number': 1, 'title': 'Error', 'narration': 'Could not generate video script. Please check your API key.', 'visual_description': '', 'duration': ''}],
        'key_takeaways': []
    }


def generate_podcast_script(text: str, api_key: str, format_type: str = 'solo') -> dict:
    """Generate an audio podcast script from text content."""
    format_instructions = {
        'solo': 'Create a solo host podcast script where one narrator explains the topic in a conversational, engaging style.',
        'interview': 'Create a two-person interview-style podcast script with a host and expert discussing the topic.',
        'discussion': 'Create a panel discussion podcast script with a host and two guests debating and exploring the topic.'
    }
    instruction = format_instructions.get(format_type, format_instructions['solo'])

    prompt = f"""{instruction}

Based on the following text:
{text[:6000]}

Return as a valid JSON object with this exact format:
{{
  "title": "Podcast Episode Title",
  "duration_estimate": "10-15 minutes",
  "intro": "Opening narration or introduction...",
  "segments": [
    {{
      "segment_number": 1,
      "title": "Segment Title",
      "speaker": "Host",
      "content": "What the speaker says in this segment...",
      "duration": "2-3 minutes"
    }}
  ],
  "outro": "Closing narration and call-to-action...",
  "show_notes": ["Key point 1", "Key point 2", "Key point 3"]
}}

JSON OBJECT:"""

    response = _call_llm(prompt, api_key)

    try:
        json_start = response.find('{')
        json_end = response.rfind('}') + 1
        if json_start >= 0 and json_end > json_start:
            podcast_data = json.loads(response[json_start:json_end])
            return podcast_data
    except json.JSONDecodeError:
        pass

    return {
        'title': 'Podcast Script',
        'duration_estimate': 'N/A',
        'intro': 'Could not generate podcast script. Please check your API key.',
        'segments': [],
        'outro': '',
        'show_notes': []
    }
