import os
import json
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
import requests

KST = timezone(timedelta(hours=9))
NOW_KST = datetime.now(KST)

RAW_API_KEY = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
if not RAW_API_KEY:
    raise ValueError("환경변수 DATA_GO_KR_API_KEY가 설정되어 있지 않습니다.")

API_KEY = urllib.parse.unquote(RAW_API_KEY)


def fetch_lh_notices(page_size: int = 30, target_type: str = "주택") -> list:
    url = "https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    params = {
        "serviceKey": API_KEY,
        "PG_SZ": page_size,
        "PAGE": 1,
    }
    if target_type == "토지":
        params["UPP_AIS_TP_CD"] = "01"

    notices = []
    try:
        res = requests.get(url, params=params, timeout=15)
        res.raise_for_status()
        data = res.json()

        ds_list = []
        if isinstance(data, list):
            for block in data:
                if "dsList" in block:
                    ds_list = block["dsList"]
                    break

        for item in ds_list:
            upp_nm = item.get("UPP_AIS_TP_NM", "")
            ais_nm = item.get("AIS_TP_CD_NM", "")
            start_dt = item.get("PAN_NT_ST_DT", "").replace(".", "-")
            end_dt = item.get("CLSG_DT", "").replace(".", "-")

            if "토지" in upp_nm or "토지" in ais_nm or target_type == "토지":
                category = "토지분양"
            elif "분양" in upp_nm:
                category = "공공분양"
            else:
                category = "공공임대"

            notices.append({
                "id": f"LH-{item.get('PAN_ID', '')}",
                "agency": "LH",
                "category": category,
                "type": ais_nm or upp_nm or category,
                "region": item.get("CNP_CD_NM", "전국"),
                "title": item.get("PAN_NM", "").strip(),
                "status": item.get("PAN_SS", "공고중"),
                "startDate": start_dt,
                "endDate": end_dt,
                "supplyScale": "토지/필지 공고문 참조" if category == "토지분양" else "공고문 참조",
                "url": item.get("DTL_URL", "https://apply.lh.or.kr/"),
            })
        print(f"[LH-{target_type}] {len(notices)}건 수집 완료")
    except Exception as e:
        print(f"[LH-{target_type}] API 호출 실패: {e}")

    return notices


def fetch_applyhome_apt(page_size: int = 30) -> list:
    url = "https://api.odcloud.kr/api/ApplyhomeInfoDetailSvc/v1/getAPTLttotPblancDetail"
    params = {
        "page": 1,
        "perPage": page_size,
        "serviceKey": API_KEY,
    }

    notices = []
    try:
        res = requests.get(url, params=params, timeout=15)
        res.raise_for_status()
        payload = res.json()
        items = payload.get("data", [])

        items.sort(key=lambda x: x.get("RCRIT_PBLANC_DE", ""), reverse=True)

        for item in items:
            house_nm = item.get("HOUSE_NM", "").strip()
            region = item.get("SUBSCRPT_AREA_CODE_NM", "전국")
            rcrit_dt = item.get("RCRIT_PBLANC_DE", "")
            bgn_dt = item.get("RCEPT_BGNDE", "")
            end_dt = item.get("RCEPT_ENDDE", "")
            builder = item.get("CNSTRCT_ENTRPS_NM", "")

            today_str = NOW_KST.strftime("%Y-%m-%d")
            if end_dt and end_dt < today_str:
                status = "마감"
            elif bgn_dt and bgn_dt <= today_str <= (end_dt or today_str):
                status = "접수중"
            else:
                status = "공고중"

            notices.append({
                "id": f"AH-{item.get('HOUSE_MANAGE_NO', '')}",
                "agency": "청약홈",
                "category": "민간분양",
                "type": item.get("HOUSE_DTL_SECD_NM", "민간분양(아파트)"),
                "region": region,
                "title": f"{house_nm} ({builder})" if builder else house_nm,
                "status": status,
                "startDate": bgn_dt or rcrit_dt,
                "endDate": end_dt,
                "supplyScale": f"{item.get('TOT_SUPLY_HSHLDCO', 0)}세대",
                "url": item.get("PBLANC_URL", "https://www.applyhome.co.kr/"),
            })
        print(f"[청약홈 APT] {len(notices)}건 수집 완료")
    except Exception as e:
        print(f"[청약홈 APT] API 호출 실패: {e}")

    return notices


def fetch_onbid_land(page_size: int = 30) -> list:
    url = "https://apis.data.go.kr/B010003/OnbidRlstListSrvc2/getRlstCltrList2"
    today_str = NOW_KST.strftime("%Y%m%d")
    end_str = (NOW_KST + timedelta(days=30)).strftime("%Y%m%d")

    # 재산유형별 개별 호출 (한 번에 묶어 호출 시 504 타임아웃 방지)
    # 0007: 압류재산, 0010: 국유재산, 0005: 기타일반재산, 0002: 공유재산
    prpt_codes = [
        ("0007", "압류재산"),
        ("0010", "국유재산"),
        ("0005", "기타일반재산"),
    ]

    notices = []
    seen_ids = set()

    for code, code_nm in prpt_codes:
        params = {
            "serviceKey": API_KEY,
            "pageNo": 1,
            "numOfRows": page_size,
            "resultType": "json",
            "prptDivCd": code,
            "bidDivCd": "0001",             # 인터넷 입찰
            "dspsMthodCd": "0001",          # 매각
            "pvctTrgtYn": "N",              # 수의계약 가능 여부
            "cltrUsgLclsCtgrId": "10000",   # 부동산 전체
            "bidPrdYmdStart": today_str,    # 오늘부터
            "bidPrdYmdEnd": end_str,        # 30일 이내
        }

        try:
            res = requests.get(url, params=params, timeout=45)
            res.raise_for_status()
            data = res.json()

            body = data.get("response", {}).get("body", data.get("body", {}))  # ← data = 와 같은 세로줄!
            raw_items = body.get("items", {})
            if isinstance(raw_items, dict):
                raw_items = raw_items.get("item", [])
            items = raw_items if isinstance(raw_items, list) else ([raw_items] if raw_items else [])

            if items:
                print(f"[캠코-온비드 샘플 키] {list(items[0].keys())}")
                print(f"[캠코-온비드 샘플 1건] {items[0]}")

            count_added = 0

            for item in items:
                title = (

                    item.get("onbidCltrNm")
                    or item.get("cltrNm")
                    or item.get("CLTR_NM")
                    or ""
                ).strip()
                sido = (item.get("lctnSdnm") or "").strip()
                sgg = (item.get("lctnSggnm") or "").strip()
                region = sido if sido else (item.get("ldnmAdrs", "전국").split()[0] if item.get("ldnmAdrs") else "전국")
                ctgr_nm = (
                    item.get("cltrUsgSclsCtgrNm")
                    or item.get("cltrUsgMclsCtgrNm")
                    or item.get("ctgrFullNm")
                    or code_nm
                ).strip()

                cltr_no = item.get("cltrMngNo") or item.get("cltrNo") or item.get("pbctNo") or title[:12]
                item_id = f"ONBID-{cltr_no}"
                if item_id in seen_ids:
                    continue
                seen_ids.add(item_id)

                raw_start = str(item.get("bidPrdYmdStart") or item.get("pbctBegnDtm") or "")[:8]
                raw_end = str(item.get("bidPrdYmdEnd") or item.get("pbctClsDtm") or "")[:8]
                start_dt = f"{raw_start[:4]}-{raw_start[4:6]}-{raw_start[6:]}" if len(raw_start) == 8 else ""
                end_dt = f"{raw_end[:4]}-{raw_end[4:6]}-{raw_end[6:]}" if len(raw_end) == 8 else ""

                min_prc = item.get("lowstBidPrc") or item.get("minBidPrc") or "공고문 참조"
                if str(min_prc).isdigit():
                    min_prc = f"최저 {int(min_prc):,}원"

                notices.append({
                    "id": item_id,
                    "agency": "캠코(온비드)",
                    "category": "온비드매물",  # ← 토지분양 대신 별도 탭으로 분리
                    "type": f"{code_nm} · {ctgr_nm}",
                    "region": f"{sido} {sgg}".strip() if sgg else region,
                    "title": title,
                    "status": item.get("pbctCltrStatNm") or "입찰중",
                    "startDate": start_dt,
                    "endDate": end_dt,
                    "supplyScale": str(min_prc),
                    "url": "https://www.onbid.co.kr/",
                })
                count_added += 1

            print(f"[캠코-온비드 {code_nm}] {count_added}건 수집 완료 (원본 {len(items)}건)")  
        except Exception as e:                                                                
            print(f"[캠코-온비드 {code_nm}] API 호출 실패: {e}")                             

        time.sleep(2)                                                                        

    print(f"[캠코-온비드 총계] {len(notices)}건 수집 완료")                                 
    return notices                                                                            





import time  # 파일 상단 import 목록에 추가

def main():
    # 기존 data.json이 있으면 불러와서 실패한 기관 데이터 보존용으로 사용
    prev_notices = []
    if os.path.exists("data.json"):
        try:
            with open("data.json", "r", encoding="utf-8") as f:
                prev_notices = json.load(f).get("notices", [])
        except Exception:
            prev_notices = []

    lh_housing = fetch_lh_notices(page_size=30, target_type="주택")
    time.sleep(2)
    lh_land = fetch_lh_notices(page_size=20, target_type="토지")
    time.sleep(2)
    ah_data = fetch_applyhome_apt(page_size=30)
    time.sleep(2)
    onbid_land = fetch_onbid_land(page_size=30)

    # 수집 실패(0건)한 기관은 기존 data.json 데이터 그대로 유지
    if not lh_housing:
        lh_housing = [x for x in prev_notices if x.get("agency") == "LH" and x.get("category") != "토지분양"]
        print(f"[LH-주택] API 실패 → 기존 데이터 {len(lh_housing)}건 유지")
    if not lh_land:
        lh_land = [x for x in prev_notices if x.get("agency") == "LH" and x.get("category") == "토지분양"]
        print(f"[LH-토지] API 실패 → 기존 데이터 {len(lh_land)}건 유지")
    if not ah_data:
        ah_data = [x for x in prev_notices if x.get("agency") == "청약홈"]
        print(f"[청약홈] API 실패 → 기존 데이터 {len(ah_data)}건 유지")
    if not onbid_land:
        onbid_land = [x for x in prev_notices if x.get("category") == "온비드매물"]
        print(f"[캠코-온비드] API 실패 → 기존 데이터 {len(onbid_land)}건 유지")

    merged = {}
    for item in lh_housing + lh_land + ah_data + onbid_land:
        merged[item["id"]] = item
    all_notices = list(merged.values())

    combined = {
        "updatedAt": NOW_KST.strftime("%Y-%m-%d %H:%M:%S KST"),
        "counts": {
            "total": len(all_notices),
            "lh": len([x for x in all_notices if x["agency"] == "LH" and x["category"] != "토지분양"]),
            "land": len([x for x in all_notices if x["category"] == "토지분양"]),
            "applyhome": len(ah_data),
            "onbid": len(onbid_land),
        },
        "notices": all_notices,
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)

    print(f"총 {combined['counts']['total']}건 data.json 저장 완료 ({combined['updatedAt']})")



if __name__ == "__main__":
    main()
