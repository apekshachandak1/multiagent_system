"""
Test all questions from questions.txt against the API
Generates a report showing which questions work and which fail
"""

import requests
import time
import json

API_URL = "http://localhost:8000/ask"
QUESTIONS_FILE = "../questions.txt"
OUTPUT_REPORT = "test_results.txt"

def load_questions(filepath):
    """Load questions from text file, skip headers and empty lines"""
    questions = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            # Skip empty lines
            if not line:
                continue
            # Skip separator lines (dashes, underscores, equals)
            if all(c in '-_=*#' for c in line):
                continue
            # Skip emoji section headers
            if line.startswith('👥') or line.startswith('📦') or line.startswith('🔧') or line.startswith('📊'):
                continue
            # Skip lines that look like titles/headers (no question words, no verb)
            if 'Question' in line and ('Bank' in line or 'All Possible' in line):
                continue
            # Skip very short lines (less than 10 chars — not a real question)
            if len(line) < 10:
                continue
            questions.append(line)
    return questions

def test_question(question):
    """Test a single question against the API"""
    try:
        response = requests.post(
            API_URL,
            json={"question": question},
            timeout=60  # Claude can be slow, give it 60 seconds
        )
        
        if response.status_code == 200:
            data = response.json()
            # Check if we got a meaningful answer
            if data.get('answer') and len(data['answer']) > 10:
                return True, data.get('answer')  # full answer
            else:
                return False, "Empty or too short answer"
        else:
            return False, f"HTTP {response.status_code}"
            
    except requests.exceptions.Timeout:
        return False, "Request timeout"
    except Exception as e:
        return False, str(e)

def main():
    print("Loading questions...")
    questions = load_questions(QUESTIONS_FILE)
    print(f"Found {len(questions)} questions to test\n")
    
    working_questions = []
    failed_questions = []
    
    for i, question in enumerate(questions, 1):
        print(f"[{i}/{len(questions)}] Testing: {question[:60]}...")
        success, result = test_question(question)
        
        if success:
            print(f"  ✓ SUCCESS")
            print(f"  Answer: {result}")
            working_questions.append(question)
        else:
            print(f"  ✗ FAILED: {result}")
            failed_questions.append((question, result))
        
        print()  # blank line after each question
        # Small delay to avoid overwhelming the API
        time.sleep(0.5)
    
    # Generate report
    print(f"\n{'='*80}")
    print(f"TEST COMPLETE")
    print(f"{'='*80}")
    print(f"Working: {len(working_questions)}/{len(questions)}")
    print(f"Failed: {len(failed_questions)}/{len(questions)}")
    
    # Write report to file
    with open(OUTPUT_REPORT, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("QUESTION TEST RESULTS\n")
        f.write("="*80 + "\n\n")
        
        f.write(f"SUMMARY\n")
        f.write(f"Total Questions: {len(questions)}\n")
        f.write(f"Working: {len(working_questions)}\n")
        f.write(f"Failed: {len(failed_questions)}\n\n")
        
        f.write("="*80 + "\n")
        f.write("WORKING QUESTIONS\n")
        f.write("="*80 + "\n")
        for q in working_questions:
            f.write(f"✓ {q}\n")
        
        if failed_questions:
            f.write("\n" + "="*80 + "\n")
            f.write("FAILED QUESTIONS\n")
            f.write("="*80 + "\n")
            for q, reason in failed_questions:
                f.write(f"✗ {q}\n")
                f.write(f"  Reason: {reason}\n\n")
    
    print(f"\nReport saved to: {OUTPUT_REPORT}")
    
    # Update questions.txt with only working questions
    if failed_questions:
        backup_file = QUESTIONS_FILE + ".backup"
        print(f"\nCreating backup: {backup_file}")
        with open(QUESTIONS_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
        with open(backup_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"Updating {QUESTIONS_FILE} with only working questions...")
        with open(QUESTIONS_FILE, 'w', encoding='utf-8') as f:
            f.write("All Possible Questions\n\n")
            f.write("👥 Customer Questions\n")
            customer_qs = [q for q in working_questions if any(word in q.lower() for word in ['customer', 'city', 'state', 'mumbai', 'delhi'])]
            for q in customer_qs:
                f.write(f"{q}\n")
            
            f.write("\n📦 Order Questions\n")
            order_qs = [q for q in working_questions if q not in customer_qs]
            for q in order_qs:
                f.write(f"{q}\n")
        
        print("✓ questions.txt updated with working questions only")

if __name__ == "__main__":
    main()
