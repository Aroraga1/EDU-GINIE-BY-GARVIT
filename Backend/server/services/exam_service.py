import json
import re
from datetime import datetime
from bson import ObjectId
from ..extensions import mongo
from .ai_service import gen_once_text


def is_valid_objectid(oid):
    try:
        ObjectId(oid)
        return True
    except Exception:
        return False


def generate_mcqs_with_pplx(summary_text, syllabus_text, topics_to_cover, count, difficulty, qtype):
    def create_fallback():
        fallback = []
        for i in range(count):
            if qtype.lower().startswith("true"):
                fallback.append({"question": f"{topics_to_cover} — statement {i+1} is correct.", "options": ["True","False"], "answer_index": 0, "explanation": ""})
            else:
                fallback.append({"question": f"What relates most to: {topics_to_cover} (item {i+1})?", "options": [f"Definition of {topics_to_cover}", "Use-case", "Counterexample", "Unrelated"], "answer_index": 0, "explanation": ""})
        return fallback

    # Build comprehensive prompt for AI to generate questions
    context_parts = []
    if summary_text and summary_text.strip():
        context_parts.append(f"Content Summary:\n{summary_text}\n")
    if syllabus_text and syllabus_text.strip():
        context_parts.append(f"Syllabus Topics:\n{syllabus_text}\n")
    if topics_to_cover and topics_to_cover.strip():
        context_parts.append(f"Specific Topics to Cover:\n{topics_to_cover}\n")
    
    context = "\n".join(context_parts) if context_parts else f"Topic: {topics_to_cover or 'General Knowledge'}"
    
    # Determine question format based on type
    if qtype.lower().startswith("true") or qtype.lower() == "true/false":
        options_format = '["True", "False"]'
        question_type_desc = "True/False questions"
    else:
        options_format = '["Option A", "Option B", "Option C", "Option D"]'
        question_type_desc = "Multiple Choice Questions (MCQ) with 4 options"
    
    # Build difficulty-specific instructions
    difficulty_instructions = {
        "beginner": "Create simple, foundational questions that test basic understanding. Use clear language and straightforward concepts.",
        "easy": "Create questions that test basic knowledge and recall. Focus on important facts and definitions.",
        "intermediate": "Create questions that require understanding and application of concepts. May include analysis and comparison.",
        "advanced": "Create challenging questions that require deep understanding, critical thinking, and synthesis of multiple concepts.",
        "expert": "Create complex questions that test advanced knowledge, problem-solving skills, and ability to apply concepts in novel situations."
    }
    difficulty_instruction = difficulty_instructions.get(difficulty.lower(), difficulty_instructions["intermediate"])
    
    # Create question diversity templates for guidance
    question_templates = [
        "What is the definition of [specific concept]?",
        "Which of the following best describes [concept]?",
        "How does [concept A] differ from [concept B]?",
        "What is the primary application of [concept]?",
        "Which scenario best illustrates [concept]?",
        "What is the relationship between [concept A] and [concept B]?",
        "What are the key characteristics of [concept]?",
        "How is [concept] typically used in practice?",
        "What would happen if [specific condition]?",
        "Which factor is most important for [concept]?"
    ]
    
    prompt = f"""You are an expert exam question generator. Your task is to generate {count} COMPLETELY UNIQUE and DISTINCT {question_type_desc} based on the following content.

{context}

CRITICAL UNIQUENESS REQUIREMENTS:
- You MUST generate {count} DIFFERENT questions - NO duplicates, NO similar questions
- Each question MUST test a DIFFERENT aspect, concept, subtopic, or application
- Each question MUST have DIFFERENT wording and structure
- Vary question types: definitions, applications, comparisons, analysis, scenarios, examples, relationships, characteristics, etc.
- Difficulty Level: {difficulty} - {difficulty_instruction}
- Question Type: {qtype}

DIVERSITY STRATEGY - Use different question approaches:
1. Definition-based questions
2. Application/scenario questions  
3. Comparison questions
4. Analysis/relationship questions
5. Characteristic/feature questions
6. Process/step questions
7. Example/case study questions
8. Conceptual understanding questions
9. Problem-solving questions
10. Critical thinking questions

YOU MUST respond with ONLY valid JSON. NO markdown, NO explanations, NO text before or after. Start with {{ and end with }}.

REQUIRED JSON FORMAT (return exactly this structure):
{{
  "questions": [
    {{
      "question": "First unique question text here",
      "options": {options_format},
      "answer_index": 0,
      "explanation": "Why this answer is correct"
    }},
    {{
      "question": "Second completely different question text",
      "options": {options_format},
      "answer_index": 1,
      "explanation": "Why this answer is correct"
    }}
  ]
}}

STRICT RULES:
- For True/False: options = ["True", "False"]
- For MCQ: exactly 4 options, answer_index = 0, 1, 2, or 3
- Each question text must be unique and different
- NO numbering in question text (don't write "Question 1:", "1.", etc.)
- NO letter prefixes in options (don't write "A. Option", just "Option")
- Generate {count} questions total
- EVERY question must be DIFFERENT from all others

Generate {count} UNIQUE questions NOW. Return ONLY the JSON:"""
    
    print(f"Exam Service: Generating {count} {qtype} questions for topic: {topics_to_cover}, difficulty: {difficulty}")
    
    # Use higher temperature for more diverse, unique questions
    # Increase max_tokens significantly to ensure all questions are generated
    # Each question needs ~200-300 tokens, so for 20 questions we need at least 6000 tokens
    max_tokens_needed = max(4000, count * 300)
    raw = gen_once_text(prompt, temperature=0.8, max_tokens=max_tokens_needed)
    
    # Check if AI response is valid (not a fallback message)
    ai_error_indicators = [
        "AI service error",
        "unable to generate",
        "gemini_api_key",
        "configure the gemini",
        "i'm an ai learning assistant, but i need",
        "i'd love to explain",
        "i understand you're asking"
    ]
    is_valid_ai_response = raw and not any(indicator in raw.lower() for indicator in ai_error_indicators)
    
    if is_valid_ai_response:
        print(f"Exam Service: Raw AI response received, length: {len(raw)}")
        
        # Try to extract JSON from response
        json_text = raw
        
        # Remove markdown code blocks if present
        if "```json" in json_text:
            json_start = json_text.find("```json") + 7
            json_end = json_text.find("```", json_start)
            if json_end > json_start:
                json_text = json_text[json_start:json_end].strip()
        elif "```" in json_text:
            json_start = json_text.find("```") + 3
            json_end = json_text.find("```", json_start)
            if json_end > json_start:
                json_text = json_text[json_start:json_end].strip()
        
        # Try to find JSON object in the response
        if not json_text.strip().startswith('{'):
            m = re.search(r'\{.*\}', json_text, re.DOTALL)
            if m:
                json_text = m.group(0)
        
        try:
            data = json.loads(json_text)
            qs = data.get("questions", [])
            if isinstance(qs, list) and qs:
                # Validate and clean questions, ensuring uniqueness
                validated_questions = []
                seen_questions = set()  # Track question text to detect duplicates
                
                for q in qs[:count]:
                    if isinstance(q, dict) and "question" in q and "options" in q:
                        question_text = q.get("question", "").strip().lower()
                        
                        # Check for duplicate or very similar questions
                        # Normalize question text for comparison (remove extra spaces, punctuation)
                        normalized = ' '.join(question_text.split())
                        is_duplicate = False
                        
                        # Check against seen questions (allow some similarity threshold)
                        for seen in seen_questions:
                            # Calculate simple similarity - if more than 70% similar, consider duplicate
                            if normalized and len(normalized) > 10:
                                # Simple word overlap check
                                seen_words = set(seen.split())
                                current_words = set(normalized.split())
                                if len(seen_words) > 0 and len(current_words) > 0:
                                    overlap = len(seen_words.intersection(current_words))
                                    similarity = overlap / max(len(seen_words), len(current_words))
                                    if similarity > 0.7 and abs(len(seen) - len(normalized)) < len(normalized) * 0.3:
                                        is_duplicate = True
                                        print(f"Exam Service: Detected duplicate question, skipping: {q.get('question', '')[:50]}...")
                                        break
                            elif normalized == seen:
                                is_duplicate = True
                                print(f"Exam Service: Detected exact duplicate question, skipping")
                                break
                        
                        if is_duplicate:
                            continue  # Skip duplicate questions
                        
                        # Ensure answer_index is valid
                        if "answer_index" not in q:
                            q["answer_index"] = 0
                        elif not isinstance(q["answer_index"], int):
                            q["answer_index"] = int(q["answer_index"]) if str(q["answer_index"]).isdigit() else 0
                        
                        # Ensure answer_index is within bounds
                        if q["answer_index"] >= len(q.get("options", [])):
                            q["answer_index"] = 0
                        
                        # Ensure explanation exists
                        if "explanation" not in q:
                            q["explanation"] = "Correct answer explanation"
                        
                        validated_questions.append(q)
                        seen_questions.add(normalized)
                
                if validated_questions:
                    print(f"Exam Service: Successfully generated {len(validated_questions)} unique questions")
                    # If we have fewer questions than requested due to duplicates, log a warning
                    if len(validated_questions) < count:
                        print(f"Exam Service: Warning - Generated {len(validated_questions)} unique questions instead of {count} (some duplicates were filtered)")
                    return validated_questions
        except json.JSONDecodeError as e:
            print(f"Exam Service: JSON decode error: {e}")
            print(f"Exam Service: Attempted to parse: {json_text[:500]}")
        except Exception as e:
            print(f"Exam Service: Error processing questions: {e}")
    
    print(f"Exam Service: Falling back to basic questions")
    return create_fallback()


def save_exam(user_id, classroom_id, title, subject, topics_to_cover, count, difficulty, qtype, time_limit, questions):
    from bson import ObjectId
    
    # Convert user_id and classroom_id to ObjectId for consistent storage
    user_object_id = ObjectId(user_id) if isinstance(user_id, str) else user_id
    classroom_object_id = ObjectId(classroom_id) if classroom_id and isinstance(classroom_id, str) else classroom_id
    
    exam_data = {
        "user_id": user_object_id,  # Store as ObjectId
        "classroom_id": classroom_object_id,  # Store as ObjectId (can be None)
        "title": title,
        "subject": subject,
        "topics_to_cover": topics_to_cover,
        "settings": {
            "count": count,
            "difficulty": difficulty,
            "question_type": qtype,
            "time_limit": time_limit,
        },
        "questions": questions,
        "created_at": datetime.utcnow(),
        "status": "ready",
    }
    result = mongo.db.exams.insert_one(exam_data)
    print(f"Exam saved: exam_id={result.inserted_id}, user_id={user_object_id}, classroom_id={classroom_object_id}")
    return str(result.inserted_id)
