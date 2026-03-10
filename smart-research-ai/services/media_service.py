import os
import uuid
import textwrap
from io import BytesIO


def generate_podcast_audio(podcast_data: dict, output_dir: str) -> str:
    """Generate actual MP3 audio podcast from script data using gTTS."""
    from gtts import gTTS

    os.makedirs(output_dir, exist_ok=True)
    filename = f"podcast_{uuid.uuid4().hex[:8]}.mp3"
    filepath = os.path.join(output_dir, filename)

    # Build full text from podcast segments
    full_text = ""
    if podcast_data.get('intro'):
        full_text += podcast_data['intro'] + " . "

    for seg in podcast_data.get('segments', []):
        speaker = seg.get('speaker', 'Host')
        content = seg.get('content', '')
        full_text += f"{speaker} says: {content} . "

    if podcast_data.get('outro'):
        full_text += podcast_data['outro']

    if not full_text.strip():
        full_text = "No content was generated for this podcast."

    # Generate audio with gTTS
    tts = gTTS(text=full_text, lang='en', slow=False)
    tts.save(filepath)

    return filename


def generate_video_file(video_data: dict, output_dir: str) -> str:
    """Generate actual MP4 video from script data using Pillow + gTTS + MoviePy."""
    from PIL import Image, ImageDraw, ImageFont
    from gtts import gTTS
    import tempfile

    os.makedirs(output_dir, exist_ok=True)
    filename = f"video_{uuid.uuid4().hex[:8]}.mp4"
    filepath = os.path.join(output_dir, filename)

    WIDTH, HEIGHT = 1280, 720
    BG_COLOR = (15, 23, 42)       # Dark slate
    ACCENT_COLOR = (16, 183, 127) # Primary green
    TEXT_COLOR = (226, 232, 240)   # Light text
    SUB_COLOR = (148, 163, 184)   # Muted text

    temp_dir = tempfile.mkdtemp()
    scene_clips = []

    try:
        scenes = video_data.get('scenes', [])
        if not scenes:
            scenes = [{'scene_number': 1, 'title': video_data.get('title', 'Video'), 'narration': 'No scenes were generated.', 'visual_description': '', 'duration': '5 seconds'}]

        for i, scene in enumerate(scenes):
            # --- Create slide image ---
            img = Image.new('RGB', (WIDTH, HEIGHT), BG_COLOR)
            draw = ImageDraw.Draw(img)

            # Try to use a nice font, fall back to default
            try:
                title_font = ImageFont.truetype("arial.ttf", 42)
                body_font = ImageFont.truetype("arial.ttf", 24)
                label_font = ImageFont.truetype("arial.ttf", 18)
            except (OSError, IOError):
                title_font = ImageFont.load_default()
                body_font = ImageFont.load_default()
                label_font = ImageFont.load_default()

            # Draw accent bar at top
            draw.rectangle([(0, 0), (WIDTH, 6)], fill=ACCENT_COLOR)

            # Scene number badge
            badge_text = f"SCENE {scene.get('scene_number', i+1)}"
            draw.rounded_rectangle([(60, 60), (220, 95)], radius=5, fill=ACCENT_COLOR)
            draw.text((75, 65), badge_text, fill=(255, 255, 255), font=label_font)

            # Title
            title = scene.get('title', f'Scene {i+1}')
            draw.text((60, 120), title, fill=TEXT_COLOR, font=title_font)

            # Narration text (wrapped)
            narration = scene.get('narration', '')
            wrapped = textwrap.fill(narration, width=65)
            lines = wrapped.split('\n')[:8]  # Max 8 lines
            y_pos = 200
            for line in lines:
                draw.text((60, y_pos), line, fill=SUB_COLOR, font=body_font)
                y_pos += 36

            # Visual description at bottom
            visual = scene.get('visual_description', '')
            if visual:
                draw.rectangle([(40, HEIGHT - 100), (WIDTH - 40, HEIGHT - 40)], fill=(30, 41, 59))
                visual_short = visual[:100] + ('...' if len(visual) > 100 else '')
                draw.text((60, HEIGHT - 85), f"🎬 {visual_short}", fill=(100, 116, 139), font=label_font)

            # Footer
            doc_title = video_data.get('title', 'Smart Research AI')
            draw.text((60, HEIGHT - 30), f"Smart Research AI  •  {doc_title}", fill=(71, 85, 105), font=label_font)

            # Save slide image
            img_path = os.path.join(temp_dir, f"slide_{i}.png")
            img.save(img_path)

            # --- Generate narration audio for this scene ---
            narr_text = narration if narration else title
            audio_path = os.path.join(temp_dir, f"audio_{i}.mp3")
            tts = gTTS(text=narr_text, lang='en', slow=False)
            tts.save(audio_path)

            scene_clips.append({'image': img_path, 'audio': audio_path})

        # --- Combine into video using MoviePy ---
        from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

        video_clips = []
        for clip_data in scene_clips:
            audio_clip = AudioFileClip(clip_data['audio'])
            duration = audio_clip.duration + 1.0  # Add 1s padding

            img_clip = ImageClip(clip_data['image'], duration=duration)
            img_clip = img_clip.with_audio(audio_clip)
            video_clips.append(img_clip)

        if video_clips:
            final = concatenate_videoclips(video_clips, method="compose")
            final.write_videofile(
                filepath,
                fps=24,
                codec='libx264',
                audio_codec='aac',
                logger=None
            )
            final.close()

    except Exception as e:
        print(f"Video generation error: {e}")
        # Create a minimal fallback video
        _create_fallback_video(filepath, str(e), temp_dir)

    finally:
        # Cleanup temp files
        import shutil
        try:
            shutil.rmtree(temp_dir, ignore_errors=True)
        except:
            pass

    return filename


def _create_fallback_video(filepath: str, error_msg: str, temp_dir: str):
    """Create a simple error video if main generation fails."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        from moviepy import ImageClip

        img = Image.new('RGB', (1280, 720), (15, 23, 42))
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arial.ttf", 28)
        except:
            font = ImageFont.load_default()
        draw.text((100, 300), "Video generation encountered an error.", fill=(239, 68, 68), font=font)
        draw.text((100, 350), f"Error: {error_msg[:80]}", fill=(148, 163, 184), font=font)

        img_path = os.path.join(temp_dir, "error_slide.png")
        img.save(img_path)

        clip = ImageClip(img_path, duration=5)
        clip.write_videofile(filepath, fps=24, codec='libx264', logger=None)
        clip.close()
    except:
        pass
