
import streamlit as st
import re
from google import genai
from google.genai import types

# ==========================================
# 1. 페이지 기본 설정
# ==========================================

st.set_page_config(
    page_title="SO-GAM AI",
    page_icon="✍️",
    layout="wide"
)

# ==========================================
# 2. 디자인 설정
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #F8F6FF;
}

.main .block-container {
    max-width: 1050px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #5B3B91 !important;
}

p, label, span {
    color: #403653;
}

div.stButton > button {
    background-color: #805AD5;
    color: white;
    border: none;
    border-radius: 12px;
    height: 48px;
    font-weight: bold;
    width: 100%;
}

div.stButton > button:hover {
    background-color: #6842B5;
    color: white;
}

div[data-baseweb="tag"] {
    background-color: #805AD5;
}

.result-box {
    background-color: white;
    border: 1px solid #DDD2F5;
    border-radius: 15px;
    padding: 22px;
    line-height: 1.9;
}

.info-box {
    background-color: #EEE8FF;
    border-radius: 12px;
    padding: 15px;
    margin-bottom: 15px;
}

.small-text {
    color: #786A91;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. 소감문 단어 30개
# ==========================================

word_categories = {
    "01. 배움과 깨달음": {
        "통찰": "사물이나 현상을 꿰뚫어 보는 깊은 이해",
        "일깨우다": "깨닫게 하다",
        "성찰": "자신의 마음을 반성하고 살핌",
        "수용": "남의 말이나 의견, 새로운 사실을 받아들임",
        "내면화": "외부의 지식이나 가치를 자기 것으로 깊이 받아들임",
        "지평": "시야나 활동 범위",
        "전환점": "어떤 계기로 이전과 다른 방향으로 바뀌는 시점"
    },

    "02. 감동과 긍정적인 감정": {
        "울림": "마음에 깊이 느껴지는 감동",
        "벅차다": "감격이나 기쁨이 마음에 가득 차오르다",
        "경이롭다": "놀랍고 신비롭다",
        "충만하다": "기쁨이나 만족감이 가득 차다",
        "매료되다": "마음이 완전히 끌리다",
        "전율": "깊은 감동이나 두려움으로 몸이 떨림",
        "환희": "큰 기쁨"
    },

    "03. 성장과 다짐": {
        "도약": "더 높은 단계로 뛰어오름",
        "원동력": "어떤 일을 해나가는 데 힘이 되는 근원",
        "밑거름": "어떤 일이 이루어지는 데 바탕이 되는 것",
        "정진": "한 가지 일에 마음을 쏟아 힘씀",
        "실천": "생각한 바를 실제로 행함",
        "기틀": "어떤 일의 가장 중요한 기초",
        "함양": "능력이나 품성 등을 기르고 닦음"
    },

    "04. 경험의 가치와 연결": {
        "유대감": "서로 깊이 연결되어 있다는 느낌",
        "시너지": "둘 이상이 합쳐져 더 큰 효과를 내는 것",
        "공감대": "서로 같은 생각이나 감정을 느끼는 부분",
        "조화": "서로 잘 어울림",
        "귀감": "본보기가 될 만한 모범",
        "발자취": "지나온 길이나 남긴 업적",
        "소회": "마음속에 품고 있는 생각이나 느낌",
        "여운": "일이 끝난 뒤에도 길게 남는 느낌",
        "이정표": "나아갈 방향을 알려주는 기준"
    }
}


# ==========================================
# 4. Gemini API 연결
# ==========================================

@st.cache_resource
def get_gemini_client(api_key):
    return genai.Client(api_key=api_key)


def get_available_models(client):

    fallback_models = [
        "gemini-3.8-flash",
        "gemini-3.1-flash",
        "gemini-2.5-flash",
        "gemini-2.0-flash"
    ]

    try:
        available = []

        for model in client.models.list(
            config={"page_size": 100}
        ):
            name = getattr(model, "name", "")

            if not name:
                continue

            model_id = name.split("/")[-1]
            lower_name = model_id.lower()

            actions = getattr(
                model,
                "supported_actions",
                None
            )

            if actions and not any(
                "generatecontent" in str(action).lower()
                for action in actions
            ):
                continue

            if (
                "gemini" in lower_name
                and "flash" in lower_name
                and not any(x in lower_name for x in [
                    "image", "audio", "tts", "live",
                    "robotics", "embedding"
                ])
            ):
                available.append(model_id)

        def model_sort_key(name):
            lower = name.lower()

            regular = "flash-lite" not in lower
            stable = not any(
                x in lower for x in ["preview", "experimental"]
            )

            numbers = tuple(
                int(x) for x in re.findall(r"\d+", name)
            )

            return (regular, stable, numbers)

        available.sort(
            key=model_sort_key,
            reverse=True
        )

        if available:
            return available

    except Exception:
        pass

    return fallback_models


# ==========================================
# 5. 소감문 생성 함수
# ==========================================

def generate_reflection(
    client,
    education,
    target_length,
    selected_words,
    personal_feeling
):

    word_text = ", ".join(selected_words)

    prompt = f"""
너는 고등학생의 학교 교육 소감문 작성을 도와주는 글쓰기 전문가야.

다음 조건에 맞춰 자연스러운 한국어 소감문을 작성해줘.

[작성 조건]

1. 교육 종류: {education}

2. 목표 글자 수: 약 {target_length}자
   - 공백과 줄바꿈을 포함한 글자 수를 기준으로 해.
   - 목표 글자 수에 최대한 가깝게 작성해줘.

3. 반드시 활용할 단어:
{word_text}

4. 사용자가 선택한 단어를 문맥에 자연스럽게 활용해줘.
   단어를 억지로 나열하지 마.

5. 문체:
   - 고등학교 1학년 학생이 직접 작성한 것처럼 자연스럽게.
   - 너무 어려운 표현이나 지나치게 전문적인 표현은 피하기.
   - 구체적이고 진솔한 느낌으로 작성하기.
   - 지나치게 과장하거나 반복적인 표현은 피하기.

6. 글의 구성:
   - 교육에 참여하게 된 내용
   - 교육을 통해 배우거나 알게 된 점
   - 인상 깊었던 부분과 느낀 점
   - 앞으로의 다짐이나 실천하고 싶은 점

7. 개인 소감이 있다면 반드시 참고해서 작성해줘.
   개인 소감이 없다면 구체적인 경험을 지어내지 말고
   교육 주제에 맞는 일반적인 성찰을 작성해줘.

[사용자가 작성한 간단한 소감]

{personal_feeling if personal_feeling else "별도의 개인 소감 없음"}

[중요]
- 소감문 본문만 출력해줘.
- 제목, 작성 과정, 설명은 출력하지 마.
- 선택한 단어가 자연스럽게 포함되도록 해줘.
- 목표 글자 수를 최대한 맞춰줘.
"""

    models = get_available_models(client)

    errors = []

    for model_name in models:

        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=4096
                )
            )

            result = response.text

            if result and result.strip():
                return result.strip(), model_name

        except Exception as e:
            errors.append(
                f"{model_name}: {str(e)[:200]}"
            )

    raise Exception(
        "사용 가능한 Gemini 모델을 찾지 못했거나 "
        "응답 생성에 실패했습니다.\n"
        + "\n".join(errors[-3:])
    )


# ==========================================
# 6. 제목 및 안내
# ==========================================

st.markdown(
    "<h1 style='text-align:center;'>✍️ SO-GAM AI</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<h3 style='text-align:center;'>나만의 소감문 작성 도우미</h3>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center; color:#85759E;'>"
    "Gemini AI가 도와주는 쉽고 자연스러운 소감문 작성"
    "</p>",
    unsafe_allow_html=True
)

st.divider()

st.markdown("""
<div class="info-box">
<b>💜 이용 방법</b><br>
교육 종류와 글자 수를 입력하고, 소감문에 활용할 단어를
5~20개 선택해 주세요.<br>
간단한 개인 소감을 추가하면 더욱 자연스러운 글을 만들 수 있어요.
</div>
""", unsafe_allow_html=True)


# ==========================================
# 7. 교육 정보 입력
# ==========================================

st.subheader("📚 01. 교육 정보")

education = st.text_input(
    "어떤 교육에 대한 소감문인가요?",
    placeholder="예: 학교폭력 예방 교육, 인성 교육, 진로 교육"
)

target_length = st.number_input(
    "원하는 소감문 글자 수",
    min_value=100,
    max_value=2000,
    value=500,
    step=50
)

st.caption(
    "공백과 줄바꿈을 포함한 글자 수를 기준으로 작성합니다."
)

st.divider()


# ==========================================
# 8. 단어 선택
# ==========================================

st.subheader("💡 02. 소감문에 활용할 단어 선택")

st.write(
    "아래 4개 주제에서 소감문에 넣고 싶은 단어를 선택해 주세요."
)

all_options = []

for category, words in word_categories.items():

    with st.expander(
        f"📌 {category} ({len(words)}개)",
        expanded=True
    ):

        for word, meaning in words.items():

            st.markdown(
                f"**{word}** : {meaning}"
            )

            all_options.append(
                f"{category} | {word} — {meaning}"
            )

selected_options = st.multiselect(
    "소감문에 사용할 단어를 선택하세요.",
    options=all_options,
    max_selections=20,
    placeholder="원하는 단어를 선택해 주세요."
)

selected_words = [
    option.split(" | ")[1].split(" — ")[0]
    for option in selected_options
]

word_count = len(selected_words)

col1, col2 = st.columns(2)

with col1:
    st.metric(
        "현재 선택한 단어",
        f"{word_count}개"
    )

with col2:
    st.metric(
        "선택 가능한 단어",
        "5~20개"
    )

if word_count < 5:
    st.warning(
        f"단어를 {5 - word_count}개 더 선택해 주세요."
    )

elif word_count <= 20:
    st.success(
        f"좋아요! {word_count}개의 단어를 선택했어요."
    )

st.divider()


# ==========================================
# 9. 개인 소감 입력
# ==========================================

st.subheader("📝 03. 나의 간단한 소감")

st.caption(
    "이 항목은 선택 사항입니다. 작성하지 않아도 소감문을 만들 수 있어요."
)

use_personal_feeling = st.checkbox(
    "나의 간단한 소감 작성하기"
)

personal_feeling = ""

if use_personal_feeling:

    personal_feeling = st.text_area(
        "교육을 듣고 느낀 점이나 기억에 남는 내용을 적어주세요.",
        placeholder=(
            "예: 평소에는 깊게 생각하지 않았던 내용인데 "
            "이번 교육을 통해 새롭게 알게 되었다."
        ),
        height=130
    )

st.divider()


# ==========================================
# 10. Gemini API 키 확인
# ==========================================

api_key = st.secrets.get("gemini_api", "")

# ==========================================
# 11. 소감문 생성
# ==========================================

st.subheader("✨ 04. AI 소감문 생성")

if st.button(
    "✨ 소감문 생성하기 / 다시 작성하기",
    use_container_width=True
):

    if not education.strip():

        st.error("교육 종류를 입력해 주세요.")

    elif word_count < 5:

        st.error("단어를 최소 5개 선택해 주세요.")

    elif word_count > 20:

        st.error("단어는 최대 20개까지 선택할 수 있어요.")

    elif use_personal_feeling and not personal_feeling.strip():

        st.error(
            "개인 소감을 작성하거나 선택 사항을 해제해 주세요."
        )

    elif not api_key:

        st.error(
            "Gemini API 키를 찾을 수 없습니다. "
            "Streamlit Secrets 설정을 확인해 주세요."
        )

    else:

        try:

            client = get_gemini_client(api_key)

            with st.spinner(
                "AI가 소감문을 작성하고 있어요. 잠시만 기다려 주세요..."
            ):

                result, model_used = generate_reflection(
                    client=client,
                    education=education,
                    target_length=int(target_length),
                    selected_words=selected_words,
                    personal_feeling=personal_feeling
                )

            st.session_state["reflection_result"] = result
            st.session_state["reflection_model"] = model_used

            st.success("소감문 작성이 완료되었어요!")

        except Exception as e:

            st.error(
                f"소감문 생성 중 오류가 발생했습니다: {e}"
            )


# ==========================================
# 12. 결과 출력
# ==========================================

if "reflection_result" in st.session_state:

    st.divider()

    st.subheader("📄 05. 소감문 작성 결과")

    result = st.session_state["reflection_result"]

    actual_length = len(result)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "실제 글자 수",
            f"{actual_length}자"
        )

    with col2:
        st.metric(
            "목표 글자 수",
            f"{int(target_length)}자"
        )

    st.text_area(
        "완성된 소감문",
        value=result,
        height=350,
        key="result_display"
    )

    st.caption(
        f"사용 모델: {st.session_state.get('reflection_model', 'Gemini')}"
    )

    st.download_button(
        label="📥 소감문 TXT 파일 다운로드",
        data=result,
        file_name="소감문.txt",
        mime="text/plain",
        use_container_width=True
    )

    st.info(
        "작성된 소감문을 읽어보고 실제 교육 경험과 "
        "자신의 생각에 맞게 수정해 주세요."
    )

    if st.button("🔄 새로운 소감문 작성하기"):

        del st.session_state["reflection_result"]

        if "reflection_model" in st.session_state:
            del st.session_state["reflection_model"]

        st.rerun()


# ==========================================
# 13. 하단 안내
# ==========================================

st.divider()

st.markdown(
    """
    <p style="text-align:center; color:#9588AA;">
    SO-GAM AI · 나의 생각을 담는 소감문 작성 도우미<br>
    Powered by Gemini AI
    </p>
    """,
    unsafe_allow_html=True
)
