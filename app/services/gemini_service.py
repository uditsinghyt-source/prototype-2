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

def parse_cv_text(text):
    """
    Parses CV text using Gemini to extract structured data.
    """
    if not api_key:
        # Mock response for testing
        return {
            "personal_info": {"name": "John Doe", "email": "john@example.com"},
            "skills": ["Python", "Flask", "React"],
            "work_experience": [{"title": "Software Engineer", "company": "Tech Corp", "duration": "2020-Present"}],
            "education": [{"degree": "BSc CS", "institution": "University", "year": "2020"}],
            "certifications": [],
            "languages": ["English"]
        }

    try:
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""
        Extract the following information from the resume text provided below.
        Return the result as a raw JSON object with the following keys:
        - personal_info (object with name, email, phone, linkedin)
        - skills (list of strings)
        - work_experience (list of objects with title, company, duration, description)
        - education (list of objects with degree, institution, year)
        - certifications (list of strings)
        - languages (list of strings)

        Resume Text:
        {text}

        Do not include any markdown formatting like ```json.
        """
        response = model.generate_content(prompt)
        text_resp = response.text.strip()

        if text_resp.startswith('```json'):
            text_resp = text_resp[7:]
        if text_resp.startswith('```'):
            text_resp = text_resp[3:]
        if text_resp.endswith('```'):
            text_resp = text_resp[:-3]

        data = json.loads(text_resp)
        return data
    except Exception as e:
        print(f"Error parsing CV: {e}")
        return {}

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
