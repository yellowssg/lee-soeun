import streamlit as st
import pandas as pd
from gtts import gTTS
import io
import os
import random

# 페이지 기본 설정
st.set_page_config(page_title="나만의 외국어 단어장", page_icon="📚", layout="centered")
st.title("📚 나만의 외국어 단어장 & 퀴즈")

# 데이터 저장 파일 이름
FILE_NAME = "my_vocab.csv"

# 지원하는 언어 목록 (표시 이름: gTTS 언어 코드)
LANG_OPTIONS = {
    "일본어": "ja",
    "영어": "en",
    "중국어": "zh-CN"
}

# 단어장 불러오기 함수
def load_data():
    if os.path.exists(FILE_NAME):
        return pd.read_csv(FILE_NAME).fillna("")
    return pd.DataFrame(columns=["단어", "뜻", "예문", "언어"])

# 단어장 저장하기 함수
def save_data(df):
    df.to_csv(FILE_NAME, index=False, encoding="utf-8-sig")

# 발음 오디오 생성 함수
def make_audio(text, lang_name):
    lang_code = LANG_OPTIONS.get(lang_name, "en")
    tts = gTTS(text=text, lang=lang_code)
    fp = io.BytesIO()
    tts.write_to_fp(fp)
    fp.seek(0)
    return fp

# 데이터 불러오기
df = load_data()

# 상단 3개 탭 구성
tab1, tab2, tab3 = st.tabs(["➕ 단어 추가", "📖 내 단어장", "🎯 퀴즈 풀기"])

# ==========================================
# 탭 1: 단어 추가
# ==========================================
with tab1:
    st.subheader("새 단어 등록하기")
    with st.form("add_word_form", clear_on_submit=True):
        lang = st.selectbox("언어 선택", list(LANG_OPTIONS.keys()))
        word = st.text_input("단어 (예: ありがとう / apple)")
        meaning = st.text_input("한국어 뜻 (예: 고맙습니다 / 사과)")
        example = st.text_area("예문 (선택 사항)", height=80)
        submitted = st.form_submit_button("내 단어장에 저장하기", use_container_width=True)

        if submitted:
            if word.strip() and meaning.strip():
                new_row = pd.DataFrame([{
                    "단어": word.strip(),
                    "뜻": meaning.strip(),
                    "예문": example.strip(),
                    "언어": lang
                }])
                df = pd.concat([df, new_row], ignore_index=True)
                save_data(df)
                st.success(f"'{word}' 단어가 저장되었습니다!")
                st.rerun()
            else:
                st.warning("단어와 뜻은 꼭 입력해 주세요.")

# ==========================================
# 탭 2: 내 단어장 (목록 & 발음 듣기)
# ==========================================
with tab2:
    st.subheader(f"저장된 단어 (총 {len(df)}개)")

    if df.empty:
        st.info("아직 저장된 단어가 없습니다. [단어 추가] 탭에서 첫 단어를 등록해 보세요!")
    else:
        search = st.text_input("🔍 단어 또는 뜻 검색", placeholder="검색어를 입력하세요...")
        
        # 검색어 필터링 (최신 등록순으로 표시)
        filtered_df = df.iloc[::-1]
        if search:
            filtered_df = filtered_df[
                filtered_df["단어"].str.contains(search, case=False) |
                filtered_df["뜻"].str.contains(search, case=False)
            ]

        for idx, row in filtered_df.iterrows():
            with st.container(border=True):
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(f"### {row['단어']}  `{row['언어']}`")
                    st.write(f"**뜻:** {row['뜻']}")
                    if row["예문"]:
                        st.caption(f"예문: {row['예문']}")
                with col2:
                    if st.button("🔊 발음", key=f"audio_{idx}"):
                        audio_bytes = make_audio(row["단어"], row["언어"])
                        st.audio(audio_bytes, format="audio/mp3", autoplay=True)
                    if st.button("🗑️ 삭제", key=f"del_{idx}"):
                        df = df.drop(idx).reset_index(drop=True)
                        save_data(df)
                        st.rerun()

# ==========================================
# 탭 3: 퀴즈 풀기
# ==========================================
with tab3:
    st.subheader("랜덤 단어 퀴즈")

    if df.empty:
        st.info("퀴즈를 풀려면 먼저 단어를 1개 이상 등록해 주세요.")
    else:
        quiz_mode = st.radio("퀴즈 방식", ["뜻 보고 단어 맞히기", "단어 보고 뜻 맞히기"], horizontal=True)

        # 현재 출제된 문제가 없으면 랜덤으로 하나 뽑기
        if "quiz_idx" not in st.session_state or st.session_state.quiz_idx >= len(df):
            st.session_state.quiz_idx = random.randint(0, len(df) - 1)

        item = df.iloc[st.session_state.quiz_idx]

        # 문제 카드 표시
        with st.container(border=True):
            if quiz_mode == "뜻 보고 단어 맞히기":
                st.caption(f"언어: {item['언어']}")
                st.markdown(f"## 문제: {item['뜻']}")
                correct_answer = item["단어"]
            else:
                st.caption(f"언어: {item['언어']}")
                st.markdown(f"## 문제: {item['단어']}")
                correct_answer = item["뜻"]

            if st.button("🔊 발음 힌트 듣기"):
                audio_bytes = make_audio(item["단어"], item["언어"])
                st.audio(audio_bytes, format="audio/mp3", autoplay=True)

        user_answer = st.text_input("정답을 입력하세요:", key="quiz_input")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("정답 확인", type="primary", use_container_width=True):
                if user_answer.strip().lower() == str(correct_answer).strip().lower():
                    st.success(f"정답입니다! 🎉 ({item['단어']} : {item['뜻']})")
                else:
                    st.error(f"아쉬워요! 정답은 **{correct_answer}** 입니다.")
                if item["예문"]:
                    st.info(f"예문: {item['예문']}")
        with col2:
            if st.button("다음 문제 ➡️", use_container_width=True):
                st.session_state.quiz_idx = random.randint(0, len(df) - 1)
                st.rerun()