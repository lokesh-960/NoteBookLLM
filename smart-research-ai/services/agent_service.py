import os
from google import genai
from google.genai import types
from config import Config
from services.ai_service import generate_video_script, generate_podcast_script

# The media folder path
MEDIA_FOLDER = os.path.join(os.path.abspath(os.path.dirname(os.path.dirname(__file__))), 'generated_media')
os.makedirs(MEDIA_FOLDER, exist_ok=True)

def create_video(doc_text: str, style: str = "educational") -> str:
    """
    Creates an AI video from the given document text.
    Uses Veo 3.1 to generate the actual MP4 video file.
    
    Args:
        doc_text: The full text content of the document to base the video on.
        style: The style of the video (e.g., "educational", "storytelling", "presentation").
    """
    try:
        api_key = os.environ.get('GEMINI_API_KEY', Config.GEMINI_API_KEY)
        # Generate script first using Groq 
        groq_key = os.environ.get('GROQ_API_KEY', Config.GROQ_API_KEY)
        video_data = generate_video_script(doc_text, groq_key, style)
        
        # Try Veo 3, fallback to MoviePy
        filename = None
        if api_key:
            try:
                from services.veo_service import generate_veo_video
                filename = generate_veo_video(video_data, MEDIA_FOLDER, api_key)
            except Exception as e:
                print(f"Agent Video Fallback: {e}")
        
        if not filename:
            from services.media_service import generate_video_file
            filename = generate_video_file(video_data, MEDIA_FOLDER)
            
        return f"Successfully generated video: {filename}"
    except Exception as e:
        return f"Failed to generate video: {str(e)}"

def create_audio_podcast(doc_text: str, format_type: str = "solo") -> str:
    """
    Creates an AI audio podcast from the given document text.
    Uses text-to-speech to generate the actual MP3 audio file.
    
    Args:
        doc_text: The full text content of the document to base the podcast on.
        format_type: The format of the podcast ("solo", "interview", "discussion").
    """
    try:
        # Generate script first
        groq_key = os.environ.get('GROQ_API_KEY', Config.GROQ_API_KEY)
        podcast_data = generate_podcast_script(doc_text, groq_key, format_type)
        
        # Generate audio
        from services.media_service import generate_podcast_audio
        filename = generate_podcast_audio(podcast_data, MEDIA_FOLDER)
        return f"Successfully generated audio podcast: {filename}"
    except Exception as e:
        return f"Failed to generate audio podcast: {str(e)}"

def run_media_agent(prompt: str) -> str:
    """Runs the Gemini agent with tools to handle media generation requests."""
    api_key = os.environ.get('GEMINI_API_KEY', Config.GEMINI_API_KEY)
    if not api_key:
        return "NO_MEDIA_REQUEST"

    try:
        client = genai.Client(api_key=api_key)
        
        # Configure Gemini to use our Python functions as tools
        config = types.GenerateContentConfig(
            tools=[create_video, create_audio_podcast],
            temperature=0.0,
            system_instruction="You are an expert AI media creator. If the user asks to create an audio podcast or a video, call the appropriate tool. If they are just asking a question, reply with EXACTLY 'NO_MEDIA_REQUEST'."
        )

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=config
        )
        
        # Check if the model called a tool
        if response.function_calls:
            for tool_call in response.function_calls:
                # Execute the tool
                if tool_call.name == "create_video":
                    result = create_video(**tool_call.args)
                    return result
                elif tool_call.name == "create_audio_podcast":
                    result = create_audio_podcast(**tool_call.args)
                    return result
            return "NO_MEDIA_REQUEST"
        else:
            # If no tools called, return the text
            if response.text and response.text.strip():
                return response.text.strip()
            return "NO_MEDIA_REQUEST"
            
    except Exception as e:
        print(f"Agent Execution Error: {e}")
        return "NO_MEDIA_REQUEST"
