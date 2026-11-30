import os
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="CareGap AI", page_icon="🏥", layout="wide")
base=Path(__file__).resolve().parent
@st.cache_data
def get_data():
    d=pd.read_csv(base/"data/2025_region_comparison.csv")
    t=pd.read_csv(base/"data/2021_2025_institutions.csv")
    t=t[t.region!="전국 공식 합계"]
    d["기관_1000가구"]=d.long_term_care_institutions_2025/d.elderly_single_households_2025*1000
    d["기관_1000명"]=d.long_term_care_institutions_2025/d.registered_population_65plus_2025_12*1000
    d["방문요양_1000가구"]=d.home_visit_care_institutions_2025/d.elderly_single_households_2025*1000
    d["요양보호사_1000가구"]=d.care_workers_regional_2025/d.elderly_single_households_2025*1000
    return d,t
d,t=get_data()
st.title("🏥 CareGap AI")
st.caption("2025년 전국 17개 시도 | 출처: KOSIS · 국민건강보험공단")
st.info("고령 1인 가구 대비 장기요양서비스의 상대적인 자원 분포를 비교합니다. 실제 서비스 부족을 입증하는 지표는 아닙니다.")
region=st.selectbox("지역을 선택하세요", d.region.tolist())
r=d.loc[d.region==region].iloc[0]
c=st.columns(4)
for col,(label,value) in zip(c,[("고령 1인 가구",f"{int(r.elderly_single_households_2025):,}가구"),("장기요양기관",f"{int(r.long_term_care_institutions_2025):,}개"),("1,000가구당 기관",f"{r['기관_1000가구']:.2f}개"),("방문요양기관",f"{int(r.home_visit_care_institutions_2025):,}개")]):
    col.metric(label,value)
st.subheader("지역별 상대 공급 비교")
metrics={"1,000가구당 기관":"기관_1000가구","1,000명당 기관":"기관_1000명","1,000가구당 방문요양기관":"방문요양_1000가구","1,000가구당 요양보호사":"요양보호사_1000가구"}
metric=st.selectbox("지표 선택",list(metrics))
column=metrics[metric]
st.bar_chart(d.sort_values(column).set_index("region")[[column]],horizontal=True)
st.subheader("2021~2025년 장기요양기관 변화")
history=t.loc[t.region==region,["2021","2022","2023","2024","2025"]].iloc[0].astype(int)
st.line_chart(pd.DataFrame({"기관 수":history.values},index=history.index))
st.subheader("17개 시도 비교표")
show=d[["region","elderly_single_households_2025","long_term_care_institutions_2025","home_visit_care_institutions_2025","care_workers_regional_2025","기관_1000가구"]].copy()
show.columns=["지역","65세 이상 1인 가구","장기요양기관","방문요양기관","요양보호사(지역별)","1,000가구당 기관"]
st.dataframe(show,hide_index=True,use_container_width=True)
st.download_button("비교표 CSV 다운로드",show.to_csv(index=False).encode("utf-8-sig"),"caregap_comparison.csv","text/csv")
growth=(history.iloc[-1]/history.iloc[0]-1)*100
statement=f"{region}: 2025년 고령 1인 가구 {int(r.elderly_single_households_2025):,}가구, 장기요양기관 {int(r.long_term_care_institutions_2025):,}개. 1,000가구당 {r['기관_1000가구']:.2f}개. 2021년 대비 기관 수 {growth:+.1f}%. 이 지표만으로 실제 돌봄 서비스 부족 여부를 판단할 수 없습니다."
st.subheader("분석 도우미")
st.write(statement)
question=st.text_input("질문을 입력하세요 (예: 부산의 현황 분석)")
if question:
    match=next((name for name in d.region if name in question),region)
    rr=d.loc[d.region==match].iloc[0]
    st.write(f"{match}: 고령 1인 가구 {int(rr.elderly_single_households_2025):,}가구, 장기요양기관 {int(rr.long_term_care_institutions_2025):,}개, 1,000가구당 기관 {rr['기관_1000가구']:.2f}개.")
    st.caption("현재 질문 응답은 사전 정의된 통계 계산이며 생성형 AI 답변이 아닙니다.")
st.subheader("AI 해석 (선택 사항)")
try:
    api_key=st.secrets.get("OPENAI_API_KEY","")
except Exception:
    api_key=os.getenv("OPENAI_API_KEY","")
if api_key and st.button("AI로 근거 기반 해석 생성"):
    try:
        from openai import OpenAI
        res=OpenAI(api_key=api_key).responses.create(
            model="gpt-4.1-mini",
            instructions="주어진 통계만 해석하세요. 실제 서비스 부족/인과관계를 단정하지 말고 데이터 기준 및 한계를 명시한 한국어 4~6문장으로 답하세요.",
            input=statement)
        st.write(res.output_text)
    except Exception as exc:
        st.error(f"AI 호출 오류: {type(exc).__name__}. API 키와 연결 상태를 확인하세요.")
elif not api_key:
    st.caption("OPENAI_API_KEY를 Streamlit Secrets에 설정하면 AI 해석 버튼을 사용할 수 있습니다. API 요금이 발생할 수 있습니다.")
with st.expander("자료 출처 및 해석의 한계"):
    st.markdown("KOSIS 2025년 성·연령별 1인 가구, 2025년 12월 주민등록인구, 국민건강보험공단 장기요양기관·인력 통계를 사용합니다. 기관 수는 제공역량과 다르며, 지역별 종사자 수는 전국 고유 인력으로 단순 합산하지 않습니다. 광주와 전남은 2025년 기준 별개 지역입니다. 상세한 방법은 `docs/analysis_methodology.md` 참조.")
