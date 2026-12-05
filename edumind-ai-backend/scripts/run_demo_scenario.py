"""
Hackathon Live Demo Scenario Runner for EduMind AI.

Exercises all 9 demonstration steps against a running backend (default: http://127.0.0.1:8000/api/v1):
1. Student onboarding
2. Diagnostic quiz
3. Genuine repeated misconception
4. Cognitive profile generation
5. AI explanation (cognitive-aware tutor)
6. Adaptive verification question
7. Updated mastery evidence
8. Retention recommendation
9. Next Best Action
"""

import os
import sys
import httpx

BASE_URL = os.getenv("EDUMIND_API_URL", "http://localhost:8000/api/v1")


def main() -> int:
    with httpx.Client(base_url=BASE_URL, timeout=30.0, trust_env=False) as client:
        # 1. Student onboarding
        reg = client.post(
            "/auth/register",
            json={
                "name": "Hackathon Demo Student",
                "learning_goal": "engineering",
                "preferred_language": "english",
                "learning_style": "visual",
            },
        )
        reg.raise_for_status()
        student = reg.json()
        sid = student["id"]
        token = student["access_token"]
        client.headers.update({"Authorization": f"Bearer {token}"})
        print(f"[1] Onboarded student id={sid}, name={student['name']}")

        # 2. Diagnostic quiz question
        q1 = client.get(f"/quiz/generate?chapter=Wave%20Optics&difficulty=medium&student_id={sid}")
        q1.raise_for_status()
        q1_data = q1.json()
        print(f"[2] Diagnostic question id={q1_data['id']} ({q1_data['chapter']}, {q1_data['difficulty_level']})")

        # 3. Genuine repeated misconception (2 high-confidence incorrect attempts)
        for idx, wrong_ans in enumerate(["d*lambda/D", "d/(D*lambda)"], start=1):
            r = client.post(
                "/cognitive/attempt",
                json={
                    "student_id": sid,
                    "question_id": q1_data["id"],
                    "subject": "Physics",
                    "concept": "Wave Optics",
                    "is_correct": False,
                    "confidence": 0.90,
                    "response_time_seconds": 12.0 + idx,
                    "difficulty": "medium",
                    "misconception_tag": "inverted_slit_spacing_ratio",
                    "question_text": q1_data["question_text"],
                    "expected_answer": q1_data["options"][q1_data["correct_option"]],
                    "student_answer": wrong_ans,
                },
            )
            r.raise_for_status()
        print("[3] Recorded 2 high-confidence incorrect attempts on Wave Optics")

        # 4. Cognitive profile generation & misconception report
        profile = client.get(f"/cognitive/profile/{sid}").json()
        misc = client.get(f"/cognitive/misconceptions/{sid}").json()
        print(
            f"[4] Cognitive Profile: mastery={profile['overall_mastery']}%, "
            f"calibration={profile['calibration_status']}, "
            f"misconceptions={len(misc['misconceptions'])} ({misc['misconceptions'][0]['analysis_source']})"
        )

        # 5. Cognitive-aware AI Tutor explanation
        tutor = client.post(
            "/tutor/chat",
            data={
                "student_id": str(sid),
                "message_text": "Why do I keep mixing up D and d in Young's double slit fringe width?",
            },
        )
        tutor.raise_for_status()
        tutor_data = tutor.json()
        print(f"[5] AI Tutor responded via {tutor_data.get('response_source')} (verification_q={bool(tutor_data.get('verification_question'))})")

        # 6. Adaptive verification question (should reduce difficulty / target prerequisite)
        q2 = client.get(f"/quiz/generate?chapter=Wave%20Optics&difficulty=medium&student_id={sid}").json()
        print(f"[6] Adaptive next question: chapter={q2['chapter']}, difficulty={q2['difficulty_level']}")

        # 7. Subsequent correct answer updates mastery evidence
        upd = client.post(
            "/cognitive/attempt",
            json={
                "student_id": sid,
                "question_id": q2["id"],
                "subject": "Physics",
                "concept": "Wave Optics",
                "is_correct": True,
                "confidence": 0.80,
                "response_time_seconds": 9.4,
                "difficulty": q2["difficulty_level"],
            },
        ).json()
        print(f"[7] Updated Wave Optics mastery: {upd['concept_mastery']['mastery_score']}% (attempts={upd['concept_mastery']['attempt_count']})")

        # 8. Retention recommendation
        ret = client.get(f"/cognitive/retention/{sid}").json()
        print(f"[8] Retention status={ret['overall_status']}, top_concept={ret['concepts'][0]['concept']}, est={ret['concepts'][0]['retention_estimate']}%")

        # 9. Next Best Action
        nba = client.get(f"/cognitive/next-action/{sid}").json()
        print(f"[9] Next Best Action ({nba['response_source']}): {nba['primary_action']['action_type']} -> {nba['primary_action']['concept']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
