import os
import json
import urllib.parse
from datetime import datetime, timezone, timedelta
import requests

KST = timezone(timedelta(hours=9))
NOW_KST = datetime.now(KST)

RAW_API_KEY = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
if not RAW_API_KEY:
    raise ValueError("환경변수 DATA_GO_KR_API_KEY가 설정되어 있지 않습니다.")

API_KEY = urllib.parse.unquote(RAW_API_KEY)


def fetch_lh_notices(page_size: int = 30) -> list:
    url = "https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    params = {
        "serviceKey": API_KEY,
        "PG_SZ": page_size,
        "PAGE": 1,
        "PAN_SS": "공고중",
    }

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
            start_dt = item.get("PAN_NT_ST_DT", "").replace(".", "-")
            end_dt = item.get("CLSG_DT", "").replace(".", "-")
            notices.append({
                "id": f"LH-{item.get('PAN_ID', '')}",
                "agency": "LH",
                "category": "공공분양" if "분양" in item.get("UPP_AIS_TP_NM", "") else "공공임대",
                "type": item.get("AIS_TP_CD_NM") or item.get("UPP_AIS_TP_NM") or "공공주택",
                "region": item.get("CNP_CD_NM", "전국"),
                "title": item.get("PAN_NM", "").strip(),
                "status": item.get("PAN_SS", "공고중"),
                "startDate": start_dt,
                "endDate": end_dt,
                "url": item.get("DTL_URL", "https://apply.lh.or.kr/"),
            })
        print(f"[LH] {len(notices)}건 수집 완료")
    except Exception as e:
        print(f"[LH] API 호출 실패: {e}")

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


def main():
    lh_data = fetch_lh_notices(page_size=30)
    ah_data = fetch_applyhome_apt(page_size=30)

    combined = {
        "updatedAt": NOW_KST.strftime("%Y-%m-%d %H:%M:%S KST"),
        "counts": {
            "total": len(lh_data) + len(ah_data),
            "lh": len(lh_data),
            "applyhome": len(ah_data),
        },
        "notices": lh_data + ah_data,
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)

    print(f"총 {combined['counts']['total']}건 data.json 저장 완료 ({combined['updatedAt']})")


if __name__ == "__main__":
    main()
