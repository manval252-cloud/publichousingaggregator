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

def filter_onbid_metro(onbid_items: list) -> list:
    allowed_regions = ("서울", "경기")
    allowed_usages = ("아파트", "토지", "대지", "임야", "전", "답", "다가구")

    filtered = []
    for item in onbid_items:
        region = item.get("region", "")
        type_text = item.get("type", "")
        title = item.get("title", "")

        if not any(r in region for r in allowed_regions):
            continue
        if not any(u in type_text or u in title for u in allowed_usages):
            continue

        copied = dict(item)
        copied["id"] = f"{item['id']}-METRO"
        copied["category"] = "온비드(수도권)"
        filtered.append(copied)

    print(f"[온비드(수도권)] {len(filtered)}건 필터링 완료 (서울·경기 / 아파트·토지·다가구)")
    return filtered

def fetch_onbid_land(page_size: int = 30) -> list:
    url = "https://apis.data.go.kr/B010003/OnbidRlstListSrvc2/getRlstCltrList2"
    today_str = NOW_KST.strftime("%Y%m%d")
    end_str = (NOW_KST + timedelta(days=30)).strftime("%Y%m%d")

    prpt_codes = [
        ("0005", "기타일반재산"),
        ("0007", "압류재산"),
        ("0010", "국유재산"),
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
            "bidDivCd": "0001",
            "dspsMthodCd": "0001",
            "pvctTrgtYn": "N",
            "cltrUsgLclsCtgrId": "10000",
            "bidPrdYmdStart": today_str,
            "bidPrdYmdEnd": end_str,
        }

        try:
            res = requests.get(url, params=params, timeout=45)
            res.raise_for_status()
            data = res.json()

            body = data.get("response", {}).get("body", data.get("body", {}))
            raw_items = body.get("items", {})
            if isinstance(raw_items, dict):
                raw_items = raw_items.get("item", [])
            items = raw_items if isinstance(raw_items, list) else ([raw_items] if raw_items else [])

            count_added = 0
            for item in items:
                title = (
                    item.get("onbidCltrNm")
                    or item.get("cltrNm")
                    or ""
                ).strip()
                sido = (item.get("lctnSdnm") or "").strip()
                sgg = (item.get("lctnSggnm") or "").strip()
                emd = (item.get("lctnEmdNm") or "").strip()
                region = f"{sido} {sgg} {emd}".strip() if (sido or sgg) else "전국"

                ctgr_nm = (
                    item.get("cltrUsgSclsCtgrNm")
                    or item.get("cltrUsgMclsCtgrNm")
                    or code_nm
                ).strip()

                cltr_no = item.get("cltrMngNo") or item.get("onbidCltrno") or item.get("pbctNo") or title[:12]
                item_id = f"ONBID-{cltr_no}"
                if item_id in seen_ids:
                    continue
                seen_ids.add(item_id)

                # 실제 키 이름으로 입찰 시작/마감일 매핑
                raw_start = str(item.get("cltrBidBgngDt") or "")[:8]
                raw_end = str(item.get("cltrBidEndDt") or "")[:8]
                start_dt = f"{raw_start[:4]}-{raw_start[4:6]}-{raw_start[6:]}" if len(raw_start) == 8 else ""
                end_dt = f"{raw_end[:4]}-{raw_end[4:6]}-{raw_end[6:]}" if len(raw_end) == 8 else ""

                # 감정평가액, 최저입찰가, 유찰횟수, 면적 조합
                details = []
                apsl_amt = item.get("apslEvlAmt")
                min_prc = item.get("lowstBidPrcIndctCont") or item.get("frstBidPrc")
                usbd_nft = item.get("usbdNft")
                land_sqms = item.get("landSqms")
                bld_sqms = item.get("bldSqms")

                if str(min_prc).isdigit():
                    details.append(f"최저 {int(min_prc):,}원")
                if str(apsl_amt).isdigit():
                    details.append(f"감정 {int(apsl_amt):,}원")
                if usbd_nft is not None and str(usbd_nft).isdigit():
                    details.append(f"유찰 {usbd_nft}회")
                if land_sqms:
                    details.append(f"토지 {land_sqms}㎡")
                if bld_sqms:
                    details.append(f"건물 {bld_sqms}㎡")

                supply_scale = " · ".join(details) if details else "공고문 참조"

                notices.append({
                    "id": item_id,
                    "agency": "캠코(온비드)",
                    "category": "온비드매물",
                    "type": f"{code_nm} · {ctgr_nm}",
                    "region": region,
                    "title": title,
                    "status": item.get("pbctStatNm") or "입찰중",
                    "startDate": start_dt,
                    "endDate": end_dt,
                    "supplyScale": supply_scale,
                    "url": "https://www.onbid.co.kr/",
                })
                count_added += 1

            print(f"[캠코-온비드 {code_nm}] {count_added}건 수집 완료 (원본 {len(items)}건)")
        except Exception as e:
            print(f"[캠코-온비드 {code_nm}] API 호출 실패: {e}")

        time.sleep(2)

    print(f"[캠코-온비드 총계] {len(notices)}건 수집 완료")
    return notices

def fetch_court_auction(page_size: int = 20) -> list:
    """
    대법원 법원경매정보(courtauction.go.kr) 물건상세검색 테스트
    - 지역: 서울특별시(11), 경기도(41)
    - 용도: 아파트, 토지(대지·전·답·임야 등), 다가구주택
    """
    url = "https://www.courtauction.go.kr/RetrieveRealEstMulDetailList.laf"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.courtauction.go.kr/RetrieveRealEstDetailInqSaList.laf",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    # 시도 코드: 서울(11), 경기(41)
    targets = [
        ("11", "서울특별시"),
        ("41", "경기도"),
    ]
    # 원하는 용도 키워드
    allowed_keywords = ("아파트", "토지", "대지", "임야", "전", "답", "다가구")

    notices = []
    seen_ids = set()

    for sido_code, sido_nm in targets:
        payload = {
            "srnID": "PNO102001",
            "page": "default20",
            "jiwonNm": "",
            "mDaepyoSidoCd": sido_code,
            "mDaepyoSiguCd": "",
            "mDaepyoDongCd": "",
            "lclDspslGdsLstUsgCd": "20000",   # 부동산
            "mclDspslGdsLstUsgCd": "",
            "sclDspslGdsLstUsgCd": "",
            "termStartDt": NOW_KST.strftime("%Y.%m.%d"),
            "termEndDt": (NOW_KST + timedelta(days=30)).strftime("%Y.%m.%d"),
            "targetRow": "1",
        }

        try:
            session = requests.Session()
            # 먼저 메인/검색 페이지를 한 번 방문해 세션 쿠키 확보
            session.get("https://www.courtauction.go.kr/", headers=headers, timeout=15)
            time.sleep(1)

            res = session.post(url, data=payload, headers=headers, timeout=20)
            res.encoding = "euc-kr"  # 대법원 사이트는 euc-kr 인코딩 사용

            if res.status_code != 200:
                print(f"[법원경매 {sido_nm}] HTTP 오류: {res.status_code}")
                continue

            if "보안문자" in res.text or "자동입력" in res.text:
                print(f"[법원경매 {sido_nm}] 보안문자(CAPTCHA) 차단 감지")
                continue

            soup = BeautifulSoup(res.text, "html.parser")
            rows = soup.select("table.Ltbl_list tbody tr")

            if not rows:
                print(f"[법원경매 {sido_nm}] 테이블 행 없음 (응답 길이: {len(res.text)})")
                continue

            count_added = 0
            for tr in rows:
                tds = tr.select("td")
                if len(tds) < 7:
                    continue

                case_no = tds[1].get_text(" ", strip=True)
                usage = tds[2].get_text(" ", strip=True)
                addr = tds[3].get_text(" ", strip=True)
                price_info = tds[5].get_text(" ", strip=True)
                date_info = tds[6].get_text(" ", strip=True)

                # 용도 필터링 (아파트, 토지, 다가구만 통과)
                if not any(kw in usage for kw in allowed_keywords):
                    continue

                item_id = f"COURT-{case_no.replace(' ', '')}"
                if item_id in seen_ids:
                    continue
                seen_ids.add(item_id)

                # 매각기일 추출 (YYYY.MM.DD 형식)
                end_dt = ""
                for part in date_info.split():
                    if len(part) >= 10 and part[4] == "." and part[7] == ".":
                        end_dt = part[:10].replace(".", "-")
                        break

                notices.append({
                    "id": item_id,
                    "agency": "법원경매",
                    "category": "법원경매",
                    "type": usage[:15],
                    "region": addr.split()[:2] if addr else [sido_nm],
                    "title": f"[{case_no}] {addr}"[:60],
                    "status": "매각진행",
                    "startDate": "",
                    "endDate": end_dt,
                    "supplyScale": price_info[:60] if price_info else "감정가/최저가 확인",
                    "url": "https://www.courtauction.go.kr/",
                })
                count_added += 1
                if count_added >= page_size:
                    break

            print(f"[법원경매 {sido_nm}] {count_added}건 수집 완료 (원본 {len(rows)}행)")
        except Exception as e:
            print(f"[법원경매 {sido_nm}] 호출 실패: {e}")

        time.sleep(2)

    print(f"[법원경매 총계] {len(notices)}건 수집 완료")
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
    onbid_land = fetch_onbid_land(page_size=50)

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
        if not onbid_land:
        onbid_land = [x for x in prev_notices if x.get("category") == "온비드매물"]
        print(f"[캠코-온비드] API 실패 → 기존 데이터 {len(onbid_land)}건 유지")

    onbid_metro = filter_onbid_metro(onbid_land)
    if not onbid_metro:
        onbid_metro = [x for x in prev_notices if x.get("category") == "온비드(수도권)"]
        print(f"[온비드(수도권)] 결과 없음 → 기존 데이터 {len(onbid_metro)}건 유지")

    merged = {}
    for item in lh_housing + lh_land + ah_data + onbid_land + onbid_metro:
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
            "onbid_metro": len(onbid_metro),
        },
        "notices": all_notices,
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)

    print(f"총 {combined['counts']['total']}건 data.json 저장 완료 ({combined['updatedAt']})")



if __name__ == "__main__":
    main()
