import os
from services.media_service import generate_podcast_audio
data = {
    'intro': 'Hello test',
    'segments': [{'speaker': 'Host', 'content': 'This is segment 1'}],
    'outro': 'Goodbye test'
}
try:
    generate_podcast_audio(data, 'generated_media')
    print("SUCCESS")
except Exception as e:
    print(f"FAILED: {str(e)}")
