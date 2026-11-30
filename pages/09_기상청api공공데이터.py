
import streamlit as st
import requests
import math
import pandas as pd
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
from urllib.parse import unquote
from geopy.geocoders import Nominatim

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="WEATHER NOW",
    page_icon="🌤️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")

API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0/getVilageFcst"
)

# ==========================================
# 2. 디자인
# ==========================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Pretendard:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Pretendard', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #f8f6ff, #eeeaff);
}

.main-title {
    font-size: 42px;
    font-weight: 800;
    color: #5536a5;
    letter-spacing: -1px;
}

.sub-title {
    color: #77718b;
    font-size: 16px;
}

.weather-main {
    background: linear-gradient(120deg, #6844c5, #9876e8);
    padding: 32px;
    border-radius: 24px;
    color: white;
    text-align: center;
    box-shadow: 0 10px 30px rgba(94,65,170,0.18);
}

.weather-main h1 {
    color: white;
    font-size: 76px;
    margin: 5px 0;
    font-weight: 800;
}

.weather-main h2 {
    color: white;
    font-size: 25px;
}

.weather-main p {
    color: #eee8ff;
    font-size: 16px;
}

.weather-card {
    background: white;
    border: 1px solid #e8e1fa;
    border-radius: 20px;
    padding: 20px 12px;
    text-align: center;
    min-height: 205px;
    box-shadow: 0 5px 15px rgba(80,55,140,0.06);
}

.weather-card h3 {
    color: #6544b0;
    font-size: 19px;
    margin-bottom: 12px;
}

.weather-card .icon {
    font-size: 38px;
    margin: 8px 0;
}

.weather-card .temp {
    font-size: 25px;
    font-weight: 800;
    color: #49347e;
}

.weather-card .desc {
    color: #77718b;
    font-size: 14px;
    margin-top: 8px;
}

.section-title {
    color: #4f378d;
    font-size: 25px;
    font-weight: 800;
    margin-top: 25px;
    margin-bottom: 15px;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 15px;
    border: 1px solid #e8e1fa;
}

div.stButton > button {
    background: #704bc6;
    color: white;
    border-radius: 12px;
    border: none;
    font-weight: 700;
}

div.stButton > button:hover {
    background: #5735a5;
    color: white;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. 시도 / 시군구 목록
# ==========================================

REGIONS = {
    "서울특별시": [
        "종로구", "중구", "용산구", "성동구", "광진구",
        "동대문구", "중랑구", "성북구", "강북구", "도봉구",
        "노원구", "은평구", "서대문구", "마포구", "양천구",
        "강서구", "구로구", "금천구", "영등포구", "동작구",
        "관악구", "서초구", "강남구", "송파구", "강동구"
    ],

    "부산광역시": [
        "중구", "서구", "동구", "영도구", "부산진구",
        "동래구", "남구", "북구", "해운대구", "사하구",
        "금정구", "강서구", "연제구", "수영구", "사상구",
        "기장군"
    ],

    "대구광역시": [
        "중구", "동구", "서구", "남구", "북구",
        "수성구", "달서구", "달성군", "군위군"
    ],

    "인천광역시": [
        "중구", "동구", "미추홀구", "연수구", "남동구",
        "부평구", "계양구", "서구", "강화군", "옹진군"
    ],

    "광주광역시": [
        "동구", "서구", "남구", "북구", "광산구"
    ],

    "대전광역시": [
        "동구", "중구", "서구", "유성구", "대덕구"
    ],

    "울산광역시": [
        "중구", "남구", "동구", "북구", "울주군"
    ],

    "세종특별자치시": [
        "세종특별자치시"
    ],

    "경기도": [
        "수원시 장안구", "수원시 권선구", "수원시 팔달구",
        "수원시 영통구", "성남시 수정구", "성남시 중원구",
        "성남시 분당구", "의정부시", "안양시 만안구",
        "안양시 동안구", "부천시", "광명시", "평택시",
        "동두천시", "안산시 상록구", "안산시 단원구",
        "고양시 덕양구", "고양시 일산동구",
        "고양시 일산서구", "과천시", "구리시", "남양주시",
        "오산시", "시흥시", "군포시", "의왕시", "하남시",
        "용인시 처인구", "용인시 기흥구", "용인시 수지구",
        "파주시", "이천시", "안성시", "김포시", "화성시",
        "광주시", "양주시", "포천시", "여주시", "연천군",
        "가평군", "양평군"
    ],

    "강원특별자치도": [
        "춘천시", "원주시", "강릉시", "동해시", "태백시",
        "속초시", "삼척시", "홍천군", "횡성군", "영월군",
        "평창군", "정선군", "철원군", "화천군", "양구군",
        "인제군", "고성군", "양양군"
    ],

    "충청북도": [
        "청주시 상당구", "청주시 서원구", "청주시 흥덕구",
        "청주시 청원구", "충주시", "제천시", "보은군",
        "옥천군", "영동군", "증평군", "진천군", "괴산군",
        "음성군", "단양군"
    ],

    "충청남도": [
        "천안시 동남구", "천안시 서북구", "공주시",
        "보령시", "아산시", "서산시", "논산시", "계룡시",
        "당진시", "금산군", "부여군", "서천군", "청양군",
        "홍성군", "예산군", "태안군"
    ],

    "전북특별자치도": [
        "전주시 완산구", "전주시 덕진구", "군산시", "익산시",
        "정읍시", "남원시", "김제시", "완주군", "진안군",
        "무주군", "장수군", "임실군", "순창군", "고창군",
        "부안군"
    ],

    "전라남도": [
        "목포시", "여수시", "순천시", "나주시", "광양시",
        "담양군", "곡성군", "구례군", "고흥군", "보성군",
        "화순군", "장흥군", "강진군", "해남군", "영암군",
        "무안군", "함평군", "영광군", "장성군", "완도군",
        "진도군", "신안군"
    ],

    "경상북도": [
        "포항시 남구", "포항시 북구", "경주시", "김천시",
        "안동시", "구미시", "영주시", "영천시", "상주시",
        "문경시", "경산시", "의성군", "청송군", "영양군",
        "영덕군", "청도군", "고령군", "성주군", "칠곡군",
        "예천군", "봉화군", "울진군", "울릉군"
    ],

    "경상남도": [
        "창원시 의창구", "창원시 성산구", "창원시 마산합포구",
        "창원시 마산회원구", "창원시 진해구", "진주시",
        "통영시", "사천시", "김해시", "밀양시", "거제시",
        "양산시", "의령군", "함안군", "창녕군", "고성군",
        "남해군", "하동군", "산청군", "함양군", "거창군",
        "합천군"
    ],

    "제주특별자치도": [
        "제주시", "서귀포시"
    ]
}

# ==========================================
# 4. 지역 좌표 검색
# ==========================================

@st.cache_data(ttl=60 * 60 * 24 * 30)
def get_location_coordinates(sido, sigungu):

    geolocator = Nominatim(
        user_agent="weather_now_streamlit_app"
    )

    if sido == "세종특별자치시":
        queries = [
            "세종특별자치시, 대한민국",
            "Sejong, South Korea"
        ]
    else:
        queries = [
            f"{sigungu}, {sido}, 대한민국",
            f"{sigungu}, {sido}, South Korea"
        ]

    for query in queries:
        try:
            location = geolocator.geocode(
                query,
                timeout=15,
                country_codes="kr"
            )

            if location:
                return location.latitude, location.longitude

        except Exception:
            continue

    return None


# ==========================================
# 5. 위도 / 경도 → 기상청 격자 변환
# ==========================================

def convert_grid(lat, lon):

    RE = 6371.00877
    GRID = 5.0

    SLAT1 = 30.0
    SLAT2 = 60.0

    OLON = 126.0
    OLAT = 38.0

    XO = 43
    YO = 136

    DEGRAD = math.pi / 180.0

    re = RE / GRID
    slat1 = SLAT1 * DEGRAD
    slat2 = SLAT2 * DEGRAD

    olon = OLON * DEGRAD
    olat = OLAT * DEGRAD

    sn = math.log(
        math.cos(slat1) / math.cos(slat2)
    ) / math.log(
        math.tan(math.pi / 4 + slat2 / 2)
        / math.tan(math.pi / 4 + slat1 / 2)
    )

    sf = (
        math.tan(math.pi / 4 + slat1 / 2) ** sn
        * math.cos(slat1)
    ) / sn

    ro = (
        re * sf /
        math.tan(math.pi / 4 + olat / 2) ** sn
    )

    ra = (
        re * sf /
        math.tan(math.pi / 4 + lat * DEGRAD / 2) ** sn
    )

    theta = lon * DEGRAD - olon

    if theta > math.pi:
        theta -= 2 * math.pi

    if theta < -math.pi:
        theta += 2 * math.pi

    theta *= sn

    nx = int(ra * math.sin(theta) + XO + 0.5)
    ny = int(ro - ra * math.cos(theta) + YO + 0.5)

    return nx, ny


# ==========================================
# 6. API 인증키
# ==========================================

try:
    SERVICE_KEY = str(st.secrets["kma_api"]).strip()

    # 인코딩된 키와 디코딩된 키 모두 대응
    if "%" in SERVICE_KEY:
        SERVICE_KEY = unquote(SERVICE_KEY)

except Exception:
    st.error(
        "API 인증키를 찾을 수 없습니다. "
        "Streamlit Cloud의 Settings → Secrets에서 "
        "kma_api를 확인해 주세요."
    )
    st.stop()


# ==========================================
# 7. 최신 발표 시각 찾기
# ==========================================

def get_base_times():

    now = datetime.now(KST) - timedelta(minutes=10)

    hours = [23, 20, 17, 14, 11, 8, 5, 2]

    candidates = []

    for day_offset in range(2):

        target_date = now.date() - timedelta(
            days=day_offset
        )

        for hour in hours:

            base_dt = datetime.combine(
                target_date,
                time(hour, 0),
                tzinfo=KST
            )

            if base_dt <= now:
                candidates.append(base_dt)

    return sorted(candidates, reverse=True)


# ==========================================
# 8. 기상청 단기예보 API 호출
# ==========================================

@st.cache_data(ttl=1800, show_spinner=False)
def get_weather_data(nx, ny, service_key):

    for base_dt in get_base_times():

        params = {
            "serviceKey": service_key,
            "pageNo": 1,
            "numOfRows": 1000,
            "dataType": "JSON",
            "base_date": base_dt.strftime("%Y%m%d"),
            "base_time": base_dt.strftime("%H00"),
            "nx": nx,
            "ny": ny
        }

        try:

            response = requests.get(
                API_URL,
                params=params,
                timeout=20
            )

            response.raise_for_status()

            result = response.json()["response"]

            header = result["header"]

            if header["resultCode"] != "00":
                continue

            items = result["body"]["items"]["item"]

            if isinstance(items, dict):
                items = [items]

            df = pd.DataFrame(items)

            if not df.empty:
                return df, base_dt

        except Exception:
            continue

    return None, None


# ==========================================
# 9. 날씨 해석
# ==========================================

def weather_info(pty, sky):

    try:
        pty = int(float(pty))
    except (ValueError, TypeError):
        pty = 0

    try:
        sky = int(float(sky))
    except (ValueError, TypeError):
        sky = 1

    weather_types = {
        0: ("맑음", "☀️"),
        1: ("비", "🌧️"),
        2: ("비/눈", "🌨️"),
        3: ("눈", "❄️"),
        4: ("소나기", "🌦️"),
        5: ("빗방울", "🌦️"),
        6: ("빗방울과 눈날림", "🌨️"),
        7: ("눈날림", "❄️")
    }

    if pty in weather_types:
        return weather_types[pty]

    sky_types = {
        1: ("맑음", "☀️"),
        3: ("구름 많음", "⛅"),
        4: ("흐림", "☁️")
    }

    return sky_types.get(
        sky,
        ("정보 없음", "🌤️")
    )


# ==========================================
# 10. 데이터 정리
# ==========================================

def prepare_weather(df):

    df = df.copy()

    df["datetime"] = pd.to_datetime(
        df["fcstDate"] + df["fcstTime"],
        format="%Y%m%d%H%M"
    )

    df["fcstValue"] = df["fcstValue"].astype(str)

    weather_df = df.pivot_table(
        index=["fcstDate", "fcstTime", "datetime"],
        columns="category",
        values="fcstValue",
        aggfunc="first"
    ).reset_index()

    for col in ["TMP", "POP", "REH", "WSD", "SKY", "PTY"]:

        if col not in weather_df.columns:
            weather_df[col] = None

    return weather_df


def get_numeric(value):

    try:
        return float(value)
    except (ValueError, TypeError):
        return None


# ==========================================
# 11. 오늘 날씨
# ==========================================

def show_today_weather(df, region_name):

    now = datetime.now(KST).replace(tzinfo=None)

    today = now.strftime("%Y%m%d")

    today_df = df[df["fcstDate"] == today].copy()

    if today_df.empty:
        today_df = df.copy()

    if today_df.empty:
        st.warning("오늘 날씨 정보가 없습니다.")
        return

    today_df["distance"] = (
        today_df["datetime"] - now
    ).abs().dt.total_seconds()

    current = today_df.sort_values(
        "distance"
    ).iloc[0]

    temp = get_numeric(current["TMP"])

    sky = current["SKY"]
    pty = current["PTY"]

    description, icon = weather_info(pty, sky)

    same_day = df[df["fcstDate"] == today]

    temps = [
        get_numeric(x)
        for x in same_day["TMP"].tolist()
    ]

    temps = [x for x in temps if x is not None]

    if temps:
        min_temp = min(temps)
        max_temp = max(temps)
    else:
        min_temp = None
        max_temp = None

    temp_text = (
        f"{temp:.1f}°"
        if temp is not None else "정보 없음"
    )

    min_text = (
        f"{min_temp:.1f}°"
        if min_temp is not None else "-"
    )

    max_text = (
        f"{max_temp:.1f}°"
        if max_temp is not None else "-"
    )

    st.markdown(
        f"""
        <div class="weather-main">
            <p>{region_name}의 오늘 날씨</p>
            <div style="font-size:75px;">{icon}</div>
            <h2>{description}</h2>
            <h1>{temp_text}</h1>
            <p>
                오늘 최저 {min_text}
                &nbsp;&nbsp;|&nbsp;&nbsp;
                오늘 최고 {max_text}
            </p>
            <p>
                기준 예보 시간:
                {current['datetime'].strftime('%H:%M')}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# 12. 시간대별 카드
# ==========================================

PERIODS = {
    "아침": (6, 11),
    "정오": (12, 17),
    "저녁": (18, 23)
}


def show_period_card(period_name, period_df):

    if period_df.empty:

        st.markdown(
            f"""
            <div class="weather-card">
                <h3>{period_name}</h3>
                <div class="icon">🌤️</div>
                <div class="desc">예보 정보 없음</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        return

    temps = [
        get_numeric(x)
        for x in period_df["TMP"].tolist()
    ]

    temps = [x for x in temps if x is not None]

    if temps:
        avg_temp = sum(temps) / len(temps)
        temp_text = f"{avg_temp:.1f}°"
    else:
        temp_text = "-"

    # 시간대 중 가장 자주 나타나는 날씨 선택
    conditions = []

    for _, row in period_df.iterrows():

        conditions.append(
            weather_info(row["PTY"], row["SKY"])
        )

    if conditions:
        condition = pd.Series(conditions).mode().iloc[0]
        description, icon = condition
    else:
        description, icon = "정보 없음", "🌤️"

    pop_values = [
        get_numeric(x)
        for x in period_df["POP"].tolist()
    ]

    pop_values = [
        x for x in pop_values if x is not None
    ]

    if pop_values:
        pop_text = f"강수확률 최대 {max(pop_values):.0f}%"
    else:
        pop_text = "강수확률 정보 없음"

    st.markdown(
        f"""
        <div class="weather-card">
            <h3>{period_name}</h3>
            <div class="icon">{icon}</div>
            <div style="color:#77718b;">{description}</div>
            <div class="temp">{temp_text}</div>
            <div class="desc">평균 기온</div>
            <div class="desc">{pop_text}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# 13. 3일 날씨 출력
# ==========================================

def show_three_days(df):

    today = datetime.now(KST).date()

    st.markdown(
        '<div class="section-title">📅 3일 날씨 예보</div>',
        unsafe_allow_html=True
    )

    for day_offset in range(3):

        target = today + timedelta(days=day_offset)

        target_str = target.strftime("%Y%m%d")

        day_df = df[
            df["fcstDate"] == target_str
        ].copy()

        day_name = ["월", "화", "수", "목", "금", "토", "일"][
            target.weekday()
        ]

        if day_offset == 0:
            label = "오늘"
        elif day_offset == 1:
            label = "내일"
        else:
            label = "모레"

        st.markdown(
            f"""
            <div class="section-title">
                {label} · {target.strftime('%m월 %d일')} ({day_name})
            </div>
            """,
            unsafe_allow_html=True
        )

        columns = st.columns(3)

        for col, (period_name, hours) in zip(
            columns,
            PERIODS.items()
        ):

            start_hour, end_hour = hours

            period_df = day_df[
                day_df["datetime"].dt.hour.between(
                    start_hour,
                    end_hour
                )
            ]

            with col:
                show_period_card(
                    period_name,
                    period_df
                )


# ==========================================
# 14. 메인 화면
# ==========================================

st.markdown(
    '<div class="main-title">🌤️ WEATHER NOW</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">기상청 단기예보 기반 지역별 날씨 서비스</div>',
    unsafe_allow_html=True
)

st.divider()

st.markdown(
    '<div class="section-title">📍 지역 선택</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

with col1:

    sido = st.selectbox(
        "시·도 선택",
        list(REGIONS.keys())
    )

with col2:

    sigungu = st.selectbox(
        "시·군·구 선택",
        REGIONS[sido]
    )

region_name = f"{sido} {sigungu}"

st.write("선택한 지역:", region_name)

if st.button("🌤️ 날씨 확인하기", use_container_width=True):

    with st.spinner("지역 정보와 날씨를 불러오는 중입니다..."):

        # 1. 지역 좌표 검색
        coordinates = get_location_coordinates(
            sido,
            sigungu
        )

        if coordinates is None:

            st.error(
                "지역 좌표를 찾을 수 없습니다. "
                "다른 지역을 선택하거나 잠시 후 다시 시도해 주세요."
            )

            st.stop()

        lat, lon = coordinates

        # 2. 기상청 격자 좌표 변환
        nx, ny = convert_grid(lat, lon)

        # 3. 날씨 데이터 가져오기
        raw_df, base_dt = get_weather_data(
            nx,
            ny,
            SERVICE_KEY
        )

        if raw_df is None:

            st.error(
                "기상청 날씨 정보를 가져오지 못했습니다. "
                "API 인증키와 활용 신청 상태를 확인해 주세요."
            )

            st.stop()

        # 4. 데이터 가공
        weather_df = prepare_weather(raw_df)

        st.success(
            f"{region_name} 날씨 정보를 불러왔습니다."
        )

        st.caption(
            f"기상청 발표 기준: {base_dt.strftime('%Y-%m-%d %H:%M')} "
            f"| 격자 좌표: {nx}, {ny}"
        )

        # 5. 오늘 날씨
        st.markdown(
            '<div class="section-title">☀️ 오늘의 날씨</div>',
            unsafe_allow_html=True
        )

        show_today_weather(
            weather_df,
            region_name
        )

        # 6. 3일 예보
        show_three_days(weather_df)

        st.divider()

        st.caption(
            "자료 출처: 기상청 단기예보 조회서비스 · "
            "지역 좌표: OpenStreetMap"
        )

else:

    st.info(
        "시·도와 시·군·구를 선택한 다음 "
        "'날씨 확인하기' 버튼을 눌러주세요."
    )

st.markdown("---")

st.caption(
    "WEATHER NOW | KMA Weather Forecast"
)
