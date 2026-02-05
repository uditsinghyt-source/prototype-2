import google.generativeai as genai
import os
import json

# Configure Gemini
api_key = os.environ.get('GEMINI_API_KEY')
if api_key:
    genai.configure(api_key=api_key)

def generate_questions(role, language, num_questions=10):
    """
    Generates interview questions using Gemini or returns mock data.
    """
    if not api_key:
        print("Warning: GEMINI_API_KEY not found. Using mock questions.")
        return _get_mock_questions(role)

    try:
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""
        Generate {num_questions} technical and behavioral interview questions for a {role} position.
        The questions should be suitable for a candidate who speaks {language}.
        Return the result as a raw JSON array of strings, for example: ["Question 1", "Question 2"].
        Do not include any markdown formatting like ```json.
        """
        response = model.generate_content(prompt)
        text = response.text.strip()
        # Clean up possible markdown code blocks
        if text.startswith('```json'):
            text = text[7:]
        if text.startswith('```'):
            text = text[3:]
        if text.endswith('```'):
            text = text[:-3]

        questions = json.loads(text)
        return questions
    except Exception as e:
        print(f"Error generating questions: {e}")
        return _get_mock_questions(role)

def evaluate_answer(question, answer, role):
    """
    Evaluates an answer using Gemini.
    Returns a dict with score (0-10) and feedback.
    """
    if not api_key:
        return {"score": 7.5, "feedback": "Good answer (Mock evaluation)."}

    try:
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""
        You are an interviewer for a {role} position.
        Question: {question}
        Candidate Answer: {answer}

        Evaluate the answer. Provide a score out of 10 and a brief feedback.
        Return the result as a raw JSON object with keys "score" (float) and "feedback" (string).
        Do not include any markdown formatting.
        """
        response = model.generate_content(prompt)
        text = response.text.strip()
         # Clean up possible markdown code blocks
        if text.startswith('```json'):
            text = text[7:]
        if text.startswith('```'):
            text = text[3:]
        if text.endswith('```'):
            text = text[:-3]

        result = json.loads(text)
        return result
    except Exception as e:
        print(f"Error evaluating answer: {e}")
        return {"score": 0, "feedback": "Error evaluating answer."}

def _get_mock_questions(role):
    return [
        f"Tell me about your experience as a {role}.",
        "What are your strengths and weaknesses?",
        "Describe a challenging project you worked on.",
        "How do you handle tight deadlines?",
        "Where do you see yourself in 5 years?",
        f"What skills make you a good {role}?",
        "How do you handle conflict in a team?",
        "What is your preferred working style?",
        "Describe a time you failed.",
        "Do you have any questions for us?"
    ]
