from app.agent import detect_language, _mock_reply

def test_language_detection():
    assert detect_language("ನನಗೆ ಸೋಫಾ ಬೇಕು") == "Kannada"
    assert detect_language("मुझे सोफा चाहिए") == "Hindi"
    assert detect_language("I need a sofa") == "English"

def test_language_override():
    assert detect_language("I need a sofa", "Kannada") == "Kannada"

def test_mock_rejects_unrelated_questions():
    reply = _mock_reply("Who won the cricket match?", "English")
    assert "only help" in reply
    assert "Mahaveer Interiors and Decorators" in reply

def test_mock_welcomes_in_store_scope():
    reply = _mock_reply("Hello", "English")
    assert "Mahaveer Interiors and Decorators" in reply

def test_mock_does_not_invent_prices():
    reply = _mock_reply("What is the price of a sofa?", "English")
    assert "₹" not in reply
    assert "requirement" in reply
