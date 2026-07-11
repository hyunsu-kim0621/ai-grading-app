
import re
from typing import Dict, List, Tuple, Optional
import streamlit as st

st.set_page_config(page_title="서논술형 자동 채점기", layout="wide")

# =========================================================
# 공통 유틸리티
# =========================================================

def norm(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"[\"'“”‘’·ㆍ,.;:!?()\[\]{}<>]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def any_in(text: str, words: List[str]) -> bool:
    t = norm(text)
    return any(norm(w) in t for w in words)

def all_groups(text: str, groups: List[List[str]]) -> bool:
    t = norm(text)
    return all(any(norm(w) in t for w in group) for group in groups)

def matched_groups(text: str, groups: List[List[str]]) -> int:
    t = norm(text)
    return sum(any(norm(w) in t for w in group) for group in groups)

def strip_method(text: str) -> str:
    return re.sub(r"\([^()]*\)\s*$", "", text or "").strip()

def extract_method(text: str) -> Optional[str]:
    m = re.search(r"\(([^()]*)\)\s*$", text or "")
    if not m:
        return None
    raw = norm(m.group(1))
    alias = {
        "정의": "정의",
        "예시": "예시",
        "인과": "인과",
        "원인과 결과": "인과",
        "분석": "분석",
        "비교": "비교와 대조",
        "대조": "비교와 대조",
        "비교와 대조": "비교와 대조",
        "비교 대조": "비교와 대조",
        "분류": "분류와 구분",
        "구분": "분류와 구분",
        "분류와 구분": "분류와 구분",
        "분류 구분": "분류와 구분",
    }
    return alias.get(raw)

# =========================================================
# 설명 방법 판정
# "용어 없이도 의미가 담기면 인정"을 위해
# 괄호 표기가 없어도 실제 문장 구조를 탐지함.
# 다만 괄호를 썼다면 실제 구조와 반드시 일치해야 함.
# =========================================================

def detect_methods(sentence: str) -> List[str]:
    t = norm(strip_method(sentence))
    found = []

    # 정의: 대상의 뜻/개념을 밝히는 구조
    if (
        re.search(r"(이란|란)\s", t)
        or any(k in t for k in ["뜻한다", "의미한다", "말한다"])
    ):
        found.append("정의")

    # 예시: 구체 사례 제시
    if any(k in t for k in ["예를 들어", "예로", "대표적으로", "등이 있다", "등을 들 수 있다"]):
        found.append("예시")

    # 인과: 원인과 결과의 방향이 모두 드러남
    if any(k in t for k in ["때문에", "이므로", "하므로", "따라서", "그 결과", "해서", "하여"]):
        found.append("인과")

    # 분석: 부분/요소로 나누어 설명
    if (
        any(k in t for k in ["요소", "부분", "구성"])
        and any(k in t for k in ["이루어", "구성되어", "나누어", "살펴보면"])
    ):
        found.append("분석")

    # 비교와 대조: 둘 이상의 대상 + 공통/차이/대비
    if (
        any(k in t for k in ["반면", "반대로", "공통점", "차이점", "다르"])
        or ("이라면" in t and "같" in t)
        or ("비해" in t)
    ):
        found.append("비교와 대조")

    # 분류와 구분: 기준 + 묶기/나누기
    if (
        any(k in t for k in ["기준", "따라"])
        and any(k in t for k in ["나뉜", "구분", "묶", "분류"])
    ):
        found.append("분류와 구분")

    return list(dict.fromkeys(found))

def method_judgement(sentence: str) -> Dict:
    declared = extract_method(sentence)
    detected = detect_methods(sentence)

    if declared is None:
        # 조건에서 명칭 표기를 요구하는 경우에는 형식 점수는 잃지만,
        # 실제 방법의 의미가 명확하면 내용상 방법 사용은 인정
        return {
            "declared": None,
            "detected": detected,
            "content_ok": bool(detected),
            "label_ok": False,
            "message": "설명 방법의 실제 구조는 확인되지만 괄호 속 명칭이 없습니다."
            if detected else "설명 방법의 구조가 확인되지 않습니다."
        }

    if declared in detected:
        return {
            "declared": declared,
            "detected": detected,
            "content_ok": True,
            "label_ok": True,
            "message": f"표기한 방법({declared})과 실제 문장 구조가 일치합니다."
        }

    return {
        "declared": declared,
        "detected": detected,
        "content_ok": False,
        "label_ok": False,
        "message": f"괄호에는 '{declared}'라고 썼지만 실제 문장 구조와 일치하지 않습니다."
    }

# =========================================================
# 세트별 기준
# =========================================================

SETS = {
    1: {
        "title": "세트 1: 사회적 촉진과 사회적 억제",
        "q1": {
            "㉠": {
                "accept": [["쉬운 과제", "비교적 쉬운 과제", "큰 노력이 필요 없는 과제",
                            "큰 노력을 들일 필요가 없는 과제", "쉬운 취미", "친숙한 과목", "좋아하는 과목"]],
                "reject": ["어려운 과제", "도전이 필요한 과제"],
                "model": "비교적 쉬운 취미 생활이나 큰 노력이 필요 없는 과제"
            },
            "㉡": {
                "accept": [
                    ["혼자", "홀로", "다른 사람 없이"],
                    ["집중", "몰입", "차분하게"],
                ],
                "reject": ["친구들과", "모임", "도서관에서 함께", "커피숍에서 함께"],
                "model": "충분히 연습하며 익숙해질 때까지 차분하게 혼자 집중함"
            },
            "㉢": {
                "accept": [["사회적 억제"]],
                "reject": ["사회적 촉진"],
                "model": "사회적 억제"
            },
        },
        "q2_topic": {
            "required_direction": [
                ["쉬운 과제", "쉬운 취미", "큰 노력이 필요 없는 과제"],
                ["어려운 과제", "도전이 필요한 과제"]
            ],
            "wrong_pairs": [
                (["어려운 과제", "도전이 필요한 과제"], ["친구들과", "함께 공부", "커피숍", "도서관", "모임"]),
                (["쉬운 과제", "쉬운 취미"], ["혼자", "고립", "조용한 방"])
            ],
            "models": {
                "비교와 대조": [
                    "쉬운 과제는 다른 사람들과 함께할 때 효율적이지만, 어려운 과제는 혼자 차분히 집중하는 것이 효율적이다. (비교와 대조)"
                ],
                "예시": [
                    "예를 들어 비교적 쉬운 과제는 커피숍이나 도서관에서 하거나 공부 모임을 만들어 함께할 수 있다. (예시)"
                ],
                "인과": [
                    "어려운 과제는 충분히 익숙해질 때까지 혼자 집중해야 하므로 차분한 환경에서 학습하는 것이 효율적이다. (인과)"
                ]
            }
        },
        "q3": {
            "visual_groups": [
                ["혼자", "홀로", "다른 사람 없이"],
                ["조용한", "차분한", "집중", "몰입"],
                ["어려운 과제", "복잡한 과제", "도전이 필요한 과제", "어려운 문제"]
            ],
            "audio_groups": [
                ["조용한", "잔잔한", "소리가 거의 없는", "무음", "작은 소리"],
                ["집중", "차분", "몰입"]
            ],
            "visual_reject": ["친구들과", "여럿이", "모임", "경쾌한", "박수"],
            "audio_reject": ["경쾌한", "신나는", "웅장한", "박수", "응원"],
            "effect_core": ["어려운 과제", "도전이 필요한 과제", "혼자", "집중", "차분"],
            "models": {
                "visual": "조용한 방에서 학생이 혼자 앉아 어려운 문제를 집중해서 푸는 모습을 보여 준다.",
                "visual_effect": "어려운 과제는 다른 사람의 영향을 줄이고 혼자 차분히 집중해야 한다는 내용을 시각적으로 전달한다.",
                "audio": "주변 소리를 거의 없애고 잔잔한 배경음만 작게 들려준다.",
                "audio_effect": "조용한 소리 환경을 통해 어려운 과제에 몰입하기 좋은 분위기를 강조한다."
            }
        }
    },
    2: {
        "title": "세트 2: 정전기",
        "q1": {
            "㉠": {
                "accept": [["높은 곳에 고여 있는 물", "고여 있는 물", "고인 물", "머물러 있는 물", "흐르지 않는 물", "정지된 물"]],
                "reject": ["흐르는 물", "폭포", "강물"],
                "model": "높은 곳에 고여 있는 물"
            },
            "㉡": {
                "accept": [["전하가 이동하지 않", "전하가 머물", "전하가 정지", "흐르지 않는 전하"]],
                "reject": ["전하가 이동", "전류가 흐름"],
                "model": "전하가 이동하지 않고 머물러 있음"
            },
            "㉢": {
                "accept": [["위험하지 않", "위험성이 없", "감전 위험이 없", "별 피해가 없"]],
                "reject": ["위험하다", "감전된다", "전압이 낮다"],
                "model": "위험하지 않음"
            },
        },
        "q2_topic": {
            "required_direction": [
                ["정전기", "전하"],
                ["이동하지 않", "머물", "고여", "흐르지 않"],
                ["위험하지 않", "피해가 없", "감전 위험이 없"]
            ],
            "wrong_pairs": [
                (["정전기"], ["전하가 이동", "흐르는 전기", "전압이 낮"]),
                (["실생활 전기"], ["고여 있는 물", "전하가 정지"])
            ],
            "models": {
                "비교와 대조": [
                    "실생활 전기가 흐르는 물과 같다면 정전기는 높은 곳에 고여 있는 물과 같다. (비교와 대조)"
                ],
                "인과": [
                    "정전기는 전하가 이동하지 않고 머물러 있으므로 전압이 높아도 위험하지 않다. (인과)"
                ],
                "정의": [
                    "정전기란 전하가 이동하지 않고 정지 상태로 머물러 있는 전기 현상을 말한다. (정의)"
                ]
            }
        },
        "q3": {
            "visual_groups": [
                ["고여 있는 물", "고인 물", "머물러 있는 물", "정지된 물"],
                ["높은 곳", "높은 곳에"],
                ["흐르지 않", "떨어지지 않", "움직이지 않"]
            ],
            "audio_groups": [
                ["조용한", "잔잔한", "소리가 거의 없는", "무음", "작은 물소리"],
                ["흐르지 않", "정지", "머무름", "고여"]
            ],
            "visual_reject": ["폭포", "흐르는 강", "쏟아지는 물", "물레방아"],
            "audio_reject": ["폭포 소리", "거세게", "웅장한 물소리", "콸콸"],
            "effect_core": ["고여 있는 물", "전하가 이동하지 않", "머물러", "위험하지 않", "정전기"],
            "models": {
                "visual": "높은 곳에 많은 물이 고여 있지만 아래로 흐르거나 떨어지지 않는 모습을 보여 준다.",
                "visual_effect": "물이 고여 있는 모습으로 전하가 이동하지 않고 머물러 있는 정전기의 특성을 쉽게 이해하게 한다.",
                "audio": "거센 물소리 없이 거의 무음에 가까운 잔잔한 배경음을 사용한다.",
                "audio_effect": "소리의 움직임을 줄여 정전기가 흐르지 않고 정지해 있다는 점을 강조한다."
            }
        }
    },
    3: {
        "title": "세트 3: 인공 지능과 예술",
        "q1": {
            "㉠": {
                "accept": [
                    ["로봇"],
                    ["피겨 스케이팅", "올림픽 경기", "경기"],
                    ["완벽", "실수 없이"]
                ],
                "reject": ["인간 선수", "노력과 열정"],
                "model": "로봇이 한 번의 실수 없이 완벽하게 피겨 스케이팅을 하는 경기"
            },
            "㉡": {
                "accept_any": [
                    ["감정을 느끼지 못", "감정이 없"],
                    ["독자적인 철학이 없", "철학이 없"],
                    ["독자적인 이야기가 없", "이야기가 없"]
                ],
                "conclusion": ["예술로 보기 어렵", "예술이 아니", "예술로 볼 수 없"],
                "reject": ["예술이다", "진정한 예술이다"],
                "model": "감정도 느끼지 못하고 독자적인 철학이나 이야기가 없으므로 예술로 보기 어렵다."
            },
            "㉢": {
                "accept_any": [
                    ["미술계에 큰 변화", "미술계의 변화"],
                    ["예술의 범주를 확장", "예술의 범위를 넓", "예술 범주 확대"],
                    ["상징적인 가치", "상징적 가치"]
                ],
                "reject": ["가치가 없다", "아무 의미가 없다"],
                "model": "기존 미술계에 큰 변화를 가져왔고 예술의 범주를 확장할 수 있다는 상징적 가치가 있다."
            },
        },
        "q2_topic": {
            "required_direction": [
                ["인간의 예술", "인간 작품", "작가"],
                ["인공 지능", "ai"],
                ["예술로 보기 어렵", "예술이 아니", "가치가 있", "상징적 가치", "범주를 확장", "미술계 변화"]
            ],
            "wrong_pairs": [
                (["인공 지능", "ai"], ["감정이 있다", "독자적 철학이 있다", "삶의 경험이 있다"]),
                (["인간의 예술", "인간 작품"], ["감정이 없다", "철학이 없다", "경험이 없다"])
            ],
            "models": {
                "비교와 대조": [
                    "인간의 예술에는 작가의 감정과 경험, 관점이 담겨 있지만 인공 지능에는 독자적인 감정과 철학이 없어 예술로 보기 어렵다. (비교와 대조)"
                ],
                "예시": [
                    "예를 들어 「에드몽 드 벨라미」는 인공 지능이 그린 작품으로 경매에서 판매되어 미술계에 큰 변화를 가져왔다. (예시)"
                ],
                "인과": [
                    "인공 지능은 감정과 독자적인 철학을 지니지 못하므로 그 그림을 인간의 예술과 같다고 보기는 어렵다. (인과)"
                ],
                "분석": [
                    "인간의 예술에는 작가의 감정, 삶의 경험, 관점, 환경과 같은 요소가 종합적으로 담겨 있다. (분석)"
                ]
            }
        },
        "q3": {
            "visual_groups": [
                ["작가", "화가", "인간"],
                ["감정", "마음", "삶의 경험", "살아온 경험", "관점", "환경"],
                ["그림을 그리", "작품을 만들", "창작"],
                ["감동", "마음을 울리", "관람객"]
            ],
            "audio_groups": [
                ["따뜻한", "감성적인", "잔잔한", "서정적인"],
                ["피아노", "현악", "배경음악", "선율"],
                ["감동", "마음", "울림", "감정"]
            ],
            "visual_reject": ["로봇이 그림", "ai가 그림", "기계가 그림", "완벽한 기술"],
            "audio_reject": ["기계음", "메트로놈", "전자음", "일정한 박자", "차갑고 정형화"],
            "effect_core": ["작가의 감정", "삶의 경험", "관점", "환경", "감동", "마음을 울림", "인간 예술"],
            "models": {
                "visual": "작가가 자신의 삶의 경험과 감정을 떠올리며 그림을 그리고, 관람객이 그 작품을 보고 감동하는 모습을 보여 준다.",
                "visual_effect": "작가의 감정과 경험, 관점이 작품에 담겨 감상자의 마음을 울린다는 인간 예술의 특성을 전달한다.",
                "audio": "따뜻하고 서정적인 피아노 선율을 사용해 감정이 점차 고조되도록 한다.",
                "audio_effect": "따뜻한 선율을 통해 인간의 감정이 담긴 예술이 감상자에게 깊은 울림을 준다는 점을 강조한다."
            }
        }
    }
}

# =========================================================
# 채점 함수
# =========================================================

def grade_q1(set_no: int, answers: Dict[str, str]) -> Dict:
    rules = SETS[set_no]["q1"]
    details = {}
    total = 0

    for blank, rule in rules.items():
        ans = answers.get(blank, "")
        t = norm(ans)
        wrong = any_in(ans, rule.get("reject", []))

        if "accept" in rule:
            ok = all_groups(ans, rule["accept"])
        else:
            ok = contains = any(
                any_in(ans, group) for group in rule.get("accept_any", [])
            )
            if "conclusion" in rule:
                ok = ok and any_in(ans, rule["conclusion"])

        if wrong:
            ok = False

        details[blank] = {
            "score": 1 if ok else 0,
            "ok": ok,
            "model": rule["model"],
            "feedback": "정답 의미가 확인됩니다." if ok else "필수 의미가 부족하거나 반대 개념이 포함되어 있습니다."
        }
        total += details[blank]["score"]

    return {"score": total, "max": 3, "details": details}


def topic_direction_ok(set_no: int, text: str) -> Tuple[bool, str]:
    rule = SETS[set_no]["q2_topic"]
    # 결론 방향: 세트별 핵심 방향 그룹 중 일정 수준 이상 충족
    matched = matched_groups(text, rule["required_direction"])
    direction_ok = matched >= 2

    # 오개념: 한 개념의 특성을 다른 개념에 잘못 귀속
    for subject_terms, wrong_terms in rule["wrong_pairs"]:
        if any_in(text, subject_terms) and any_in(text, wrong_terms):
            return False, "한 개념의 특성을 다른 개념에 적용한 오개념이 확인됩니다."

    if not direction_ok:
        return False, "문항이 요구한 결론 방향이 충분히 드러나지 않습니다."
    return True, "문항의 핵심 결론 방향이 확인됩니다."


def grade_q2(set_no: int, s1: str, s2: str) -> Dict:
    j1 = method_judgement(s1)
    j2 = method_judgement(s2)

    # 실제 사용 방법 결정: 표기와 구조가 일치하면 표기값,
    # 표기가 없고 구조가 명확하면 탐지된 첫 방법 인정
    m1 = j1["declared"] if j1["content_ok"] and j1["declared"] else (j1["detected"][0] if j1["detected"] else None)
    m2 = j2["declared"] if j2["content_ok"] and j2["declared"] else (j2["detected"][0] if j2["detected"] else None)

    distinct = bool(m1 and m2 and m1 != m2)

    d1_ok, d1_msg = topic_direction_ok(set_no, strip_method(s1))
    d2_ok, d2_msg = topic_direction_ok(set_no, strip_method(s2))
    combined_ok, combined_msg = topic_direction_ok(set_no, strip_method(s1) + " " + strip_method(s2))

    # 두 문장 각각 2점: 방법 구조 1, 내용 방향 1
    # 서로 다른 방법 조건 1점, 형식 표기 1점
    score = 0
    score += 1 if j1["content_ok"] else 0
    score += 1 if d1_ok else 0
    score += 1 if j2["content_ok"] else 0
    score += 1 if d2_ok else 0
    score += 1 if distinct else 0
    score += 1 if (j1["label_ok"] and j2["label_ok"]) else 0

    # 외부 배경지식은 자동 판정 제외
    teacher_check = "지문 밖 정보 사용 여부는 자동 판정에서 제외하며 교사 확인이 필요합니다."

    return {
        "score": score,
        "max": 6,
        "sentence1": {**j1, "direction_ok": d1_ok, "direction_msg": d1_msg, "method": m1},
        "sentence2": {**j2, "direction_ok": d2_ok, "direction_msg": d2_msg, "method": m2},
        "distinct": distinct,
        "combined_ok": combined_ok,
        "combined_msg": combined_msg,
        "teacher_check": teacher_check,
        "models": SETS[set_no]["q2_topic"]["models"]
    }


def linked(effect: str, element: str, core_words: List[str]) -> bool:
    # 요소와 효과의 직접 연결:
    # 1) 요소에 쓰인 핵심 표현이 효과에 재등장하거나
    # 2) 세트 핵심 개념이 효과에 등장해야 함
    e = norm(effect)
    a = norm(element)

    element_tokens = [tok for tok in re.split(r"\s+", a) if len(tok) >= 2]
    overlap = any(tok in e for tok in element_tokens)
    core = any_in(effect, core_words)
    return overlap or core


def grade_q3(set_no: int, visual: str, visual_effect: str, audio: str, audio_effect: str) -> Dict:
    rule = SETS[set_no]["q3"]

    v_count = matched_groups(visual, rule["visual_groups"])
    a_count = matched_groups(audio, rule["audio_groups"])
    v_wrong = any_in(visual, rule["visual_reject"])
    a_wrong = any_in(audio, rule["audio_reject"])

    # 시각/청각 요소 각 2점
    # 시각: 3개 이상 핵심 그룹=2, 2개=1, 그 미만 또는 반대개념=0
    if v_wrong:
        v_score = 0
    else:
        v_score = 2 if v_count >= 3 else (1 if v_count >= 2 else 0)

    # 청각: 2개 이상 핵심 그룹=2, 1개=1, 반대개념=0
    if a_wrong:
        a_score = 0
    else:
        a_score = 2 if a_count >= 2 else (1 if a_count >= 1 else 0)

    ve_link = linked(visual_effect, visual, rule["effect_core"])
    ae_link = linked(audio_effect, audio, rule["effect_core"])

    # 효과 각 1점: 앞 요소와 연결 + 지문 핵심 개념
    ve_score = 1 if (ve_link and any_in(visual_effect, rule["effect_core"])) else 0
    ae_score = 1 if (ae_link and any_in(audio_effect, rule["effect_core"])) else 0

    return {
        "score": v_score + ve_score + a_score + ae_score,
        "max": 6,
        "visual": {
            "score": v_score, "max": 2, "matched_groups": v_count,
            "wrong": v_wrong,
            "feedback": "세트 핵심 개념을 시각적으로 반영했습니다." if v_score == 2
                        else "핵심 개념 일부만 반영했습니다." if v_score == 1
                        else "그럴듯한 장면 묘사에 그쳤거나 반대 개념을 사용했습니다."
        },
        "visual_effect": {
            "score": ve_score, "max": 1, "linked": ve_link,
            "feedback": "시각 요소와 효과가 직접 연결됩니다." if ve_score else "시각 요소와 효과의 연결 또는 지문 근거가 부족합니다."
        },
        "audio": {
            "score": a_score, "max": 2, "matched_groups": a_count,
            "wrong": a_wrong,
            "feedback": "세트 핵심 개념을 청각적으로 반영했습니다." if a_score == 2
                        else "핵심 개념 일부만 반영했습니다." if a_score == 1
                        else "청각 요소가 지문 핵심과 무관하거나 반대 방향입니다."
        },
        "audio_effect": {
            "score": ae_score, "max": 1, "linked": ae_link,
            "feedback": "청각 요소와 효과가 직접 연결됩니다." if ae_score else "청각 요소와 효과의 연결 또는 지문 근거가 부족합니다."
        },
        "models": rule["models"]
    }

# =========================================================
# UI
# =========================================================

st.title("2회고사 대비 서·논술형 자동 채점기")
st.caption("세트별 개념 사전을 분리하여 오개념·결론 방향·설명 방법·영상 요소 연결성을 점검합니다.")

set_no = st.selectbox(
    "문항 세트",
    [1, 2, 3],
    format_func=lambda x: SETS[x]["title"]
)

tab1, tab2, tab3, tab4 = st.tabs(["서·논술형 1", "서·논술형 2", "서·논술형 3", "모범답안 전체"])

with tab1:
    st.subheader("표 빈칸 채우기")
    cols = st.columns(3)
    q1_answers = {}
    for i, blank in enumerate(["㉠", "㉡", "㉢"]):
        q1_answers[blank] = cols[i].text_area(blank, height=110, key=f"q1_{set_no}_{blank}")

    if st.button("1번 채점", key=f"grade_q1_{set_no}"):
        result = grade_q1(set_no, q1_answers)
        st.metric("점수", f'{result["score"]} / {result["max"]}')
        for blank, d in result["details"].items():
            with st.expander(f"{blank}: {'정답' if d['ok'] else '오답'}", expanded=True):
                st.write(d["feedback"])
                st.write("모범답안:", d["model"])

with tab2:
    st.subheader("설명 방법 2가지 활용 문장 쓰기")
    s1 = st.text_area("(1)", height=130, key=f"q2_1_{set_no}")
    s2 = st.text_area("(2)", height=130, key=f"q2_2_{set_no}")

    if st.button("2번 채점", key=f"grade_q2_{set_no}"):
        result = grade_q2(set_no, s1, s2)
        st.metric("점수", f'{result["score"]} / {result["max"]}')

        for label, info in [("(1)", result["sentence1"]), ("(2)", result["sentence2"])]:
            with st.expander(label, expanded=True):
                st.write("인식된 설명 방법:", info["method"] or "없음")
                st.write(info["message"])
                st.write(info["direction_msg"])

        st.write("서로 다른 설명 방법:", "충족" if result["distinct"] else "미충족")
        st.warning(result["teacher_check"])

        st.markdown("#### 선택 가능한 설명 방법별 모범답안")
        for method, models in result["models"].items():
            st.markdown(f"**{method}**")
            for model in models:
                st.write("·", model)

with tab3:
    st.subheader("영상 기획안: 시각·청각 요소와 효과")
    c1, c2 = st.columns(2)
    with c1:
        visual = st.text_area("시각 요소(Ⓐ)", height=130, key=f"v_{set_no}")
        visual_effect = st.text_area("시각 요소의 효과", height=130, key=f"ve_{set_no}")
    with c2:
        audio = st.text_area("청각 요소(Ⓑ)", height=130, key=f"a_{set_no}")
        audio_effect = st.text_area("청각 요소의 효과", height=130, key=f"ae_{set_no}")

    if st.button("3번 채점", key=f"grade_q3_{set_no}"):
        result = grade_q3(set_no, visual, visual_effect, audio, audio_effect)
        st.metric("점수", f'{result["score"]} / {result["max"]}')

        rows = [
            ("시각 요소", result["visual"]),
            ("시각 효과", result["visual_effect"]),
            ("청각 요소", result["audio"]),
            ("청각 효과", result["audio_effect"]),
        ]
        for name, info in rows:
            st.write(f"**{name}: {info['score']} / {info['max']}점**")
            st.write(info["feedback"])

        st.markdown("#### 모범답안")
        models = result["models"]
        st.write("시각 요소:", models["visual"])
        st.write("시각 효과:", models["visual_effect"])
        st.write("청각 요소:", models["audio"])
        st.write("청각 효과:", models["audio_effect"])

with tab4:
    st.subheader(f"{SETS[set_no]['title']} 모범답안")
    st.markdown("### 서·논술형 1")
    for blank, rule in SETS[set_no]["q1"].items():
        st.write(f"**{blank}** {rule['model']}")

    st.markdown("### 서·논술형 2 — 설명 방법별")
    for method, models in SETS[set_no]["q2_topic"]["models"].items():
        st.write(f"**{method}**")
        for model in models:
            st.write("·", model)

    st.markdown("### 서·논술형 3")
    for key, label in [
        ("visual", "시각 요소"),
        ("visual_effect", "시각 효과"),
        ("audio", "청각 요소"),
        ("audio_effect", "청각 효과"),
    ]:
        st.write(f"**{label}** {SETS[set_no]['q3']['models'][key]}")

st.divider()
st.caption(
    "주의: 외부 배경지식 사용 여부, 문장 전체의 자연스러운 논리 흐름, 맞춤법·문법은 "
    "정규식 기반 자동 판정에 한계가 있으므로 최종적으로 교사가 확인해야 합니다."
)
