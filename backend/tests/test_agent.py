from app.agent import detect_language

def test_language_detection():
    assert detect_language("ನನಗೆ ಸೋಫಾ ಬೇಕು") == "Kannada"
    assert detect_language("मुझे सोफा चाहिए") == "Hindi"
    assert detect_language("I need a sofa") == "English"

def test_language_override():
    assert detect_language("I need a sofa", "Kannada") == "Kannada"
