import requests

def test_chat():
    print("Testing Chat Endpoint...")
    try:
        res = requests.post('http://127.0.0.1:5000/api/chat', json={'document_id': 1, 'query': 'What is this document about?', 'persona': 'normal'})
        print("Status:", res.status_code)
        if res.status_code != 200:
            print("Error HTML/Text:", res.text)
        else:
            print("Response:", res.json())
    except Exception as e:
        print("Request Failed:", e)

if __name__ == '__main__':
    test_chat()
