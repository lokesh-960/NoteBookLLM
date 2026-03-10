import requests
import time

def test_endpoints():
    print("Testing Podcast Endpoint...")
    try:
        res = requests.post('http://127.0.0.1:5000/api/podcast', json={'document_id': 1, 'format': 'solo'}, timeout=60)
        print("Podcast Status:", res.status_code)
        data = res.json()
        print("Podcast Response Keys:", data.keys())
        if 'error' in data:
            print("Podcast ERROR:", data['error'])
        if 'media_url' in data:
            print("Podcast SUCCESS! URL:", data['media_url'])
    except Exception as e:
        print("Podcast Request Failed:", e)
        
    print("\nTesting Video Endpoint...")
    try:
        res = requests.post('http://127.0.0.1:5000/api/video', json={'document_id': 1, 'style': 'educational'}, timeout=120)
        print("Video Status:", res.status_code)
        data = res.json()
        print("Video Response Keys:", data.keys())
        if 'error' in data:
            print("Video ERROR:", data['error'])
        if 'media_url' in data:
            print("Video SUCCESS! URL:", data['media_url'])
    except Exception as e:
        print("Video Request Failed:", e)

if __name__ == '__main__':
    test_endpoints()
