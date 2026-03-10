import os
import uuid
import time
from google import genai

def generate_veo_video(video_data: dict, output_dir: str, api_key: str) -> str:
    """Generate actual MP4 video using Google Veo 3.1 API (veo-3.1-generate-preview)."""
    os.makedirs(output_dir, exist_ok=True)
    filename = f"veo_video_{uuid.uuid4().hex[:8]}.mp4"
    filepath = os.path.join(output_dir, filename)

    # Convert the AI structured script into a single prompt for Veo
    title = video_data.get('title', '')
    scenes = video_data.get('scenes', [])
    
    veo_prompt = f"Video Title: {title}\n\n"
    for scene in scenes:
        veo_prompt += f"Scene {scene.get('scene_number', '')}: {scene.get('title', '')}\n"
        veo_prompt += f"Visuals: {scene.get('visual_description', '')}\n"
        veo_prompt += f"Narration (Audio): {scene.get('narration', '')}\n\n"

    # Limit prompt length if needed
    if len(veo_prompt) > 2000:
        veo_prompt = veo_prompt[:2000]

    # Initialize Gemini client
    client = genai.Client(api_key=api_key)

    try:
        # Start the video generation operation
        print(f"Starting Veo 3 video generation with prompt:\n{veo_prompt[:100]}...")
        operation = client.models.generate_videos(
            model="veo-3.1-generate-preview",
            prompt=veo_prompt,
        )

        # Poll until done
        while not operation.done:
            print("Waiting for Veo video generation to complete...")
            time.sleep(10)
            operation = client.operations.get(operation=operation)

        # Get the result and save
        generated_video = operation.response.generated_videos[0]
        client.files.download(file=generated_video.video, download_path=filepath)
        print(f"Veo video saved to {filepath}")

        return filename

    except Exception as e:
        print(f"Veo video generation error: {e}")
        # Re-raise so the route can catch it and report to user
        raise Exception(f"Failed to generate Veo video: {str(e)}")
