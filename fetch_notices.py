<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>청약 모아보기 (공공임대 · 청약홈 민간분양)</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Pretendard", "Noto Sans KR", sans-serif;
      background-color: #f8fafc;
      color: #0f172a;
    }
    .line-clamp-2 {
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
  </style>
</head>
<body class="min-h-screen antialiased">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 py-6 sm:py-8">
    <!-- 헤더 -->
    <header class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-6">
      <div>
        <div class="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 text-xs font-semibold mb-2">
          <span>●</span> LH · SH · GH · 청약홈 통합 대시보드
        </div>
        <h1 class="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">
          청약 모아보기
        </h1>
        <p id="last-updated" class="text-xs sm:text-sm text-slate-500 mt-1">
          기준일: 2026-12-29 (KST) · 데이터 불러오는 중...
        </p>
      </div>
      <div class="flex items-center gap-2">
        <button id="bookmark-toggle" type="button"
          class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-sm font-medium text-slate-700 hover:bg-slate-50 transition">
          <span>★</span> 관심 공고만 보기 <span id="bookmark-badge" class="ml-0.5 px-1.5 py-0.5 text-xs rounded-full bg-amber-100 text-amber-800">0</span>
        </button>
      </div>
    </header>

    <!-- 상단 KPI 카드 -->
    <section class="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-6">
      <div class="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-sm">
        <div class="text-xs font-medium text-slate-500">전체 공고</div>
        <div id="kpi-total" class="text-2xl font-bold text-slate-900 mt-1">0</div>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-sm">
        <div class="text-xs font-medium text-rose-600">마감 임박 (D-3 이내)</div>
        <div id="kpi-closing" class="text-2xl font-bold text-rose-600 mt-1">0</div>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-sm">
        <div class="text-xs font-medium text-emerald-600">공공임대 · 공공분양</div>
        <div id="kpi-public" class="text-2xl font-bold text-emerald-600 mt-1">0</div>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-sm">
        <div class="text-xs font-medium text-purple-600">청약홈 민간분양</div>
        <div id="kpi-private" class="text-2xl font-bold text-purple-600 mt-1">0</div>
      </div>
    </section>

    <!-- 필터 & 검색 바 -->
    <section class="bg-white rounded-2xl border border-slate-200/80 p-4 sm:p-5 shadow-sm mb-6 space-y-4">
      <!-- 카테고리 탭 -->
      <div class="flex flex-wrap items-center gap-2 border-b border-slate-100 pb-3">
        <button data-cat="ALL" class="cat-btn px-3.5 py-1.5 rounded-lg text-sm font-semibold bg-slate-900 text-white">전체 보기</button>
        <button data-cat="PUBLIC" class="cat-btn px-3.5 py-1.5 rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-100">공공임대 / 공공분양</button>
        <button data-cat="PRIVATE" class="cat-btn px-3.5 py-1.5 rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-100">청약홈 민간분양</button>
      </div>

      <!-- 검색 & 세부 필터 -->
      <div class="grid grid-cols-1 md:grid-cols-12 gap-3">
        <div class="md:col-span-5">
          <input id="search-input" type="text" placeholder="단지명, 지역(용인, 서울, 동탄 등), 건설사 검색..."
            class="w-full px-3.5 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
        </div>
        <div class="md:col-span-2">
          <select id="agency-filter" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500">
            <option value="ALL">전체 기관</option>
            <option value="LH">LH (한국토지주택공사)</option>
            <option value="SH">SH (서울주택도시공사)</option>
            <option value="GH">GH (경기주택도시공사)</option>
            <option value="iH">iH (인천도시공사)</option>
            <option value="청약홈">청약홈 (민간분양)</option>
          </select>
        </div>
        <div class="md:col-span-3">
          <select id="type-filter" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500">
            <option value="ALL">전체 주택유형</option>
            <option value="행복주택">행복주택</option>
            <option value="국민임대">국민임대</option>
            <option value="공공분양">공공분양</option>
            <option value="청년안심주택">청년안심주택</option>
            <option value="민간분양(아파트)">민간분양(아파트)</option>
            <option value="무순위/줍줍">무순위/줍줍</option>
          </select>
        </div>
        <div class="md:col-span-2">
          <select id="sort-filter" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500">
            <option value="DEADLINE">마감 임박순</option>
            <option value="LATEST">최신 등록순</option>
          </select>
        </div>
      </div>
    </section>

    <!-- 카드 리스트 -->
    <main id="notices-container" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"></main>

    <!-- 하단 안내 -->
    <footer class="mt-8 pt-4 border-t border-slate-200 text-xs text-slate-400 flex flex-col sm:flex-row justify-between gap-2">
      <span>※ 실제 청약 신청 전 각 기관(LH·SH·청약홈) 공식 입주자모집공고문을 반드시 확인하세요.</span>
      <span id="data-source-badge">데이터 소스: 2026-12-29 내장 샘플</span>
    </footer>
  </div>

  <!-- 상세 모달 -->
  <div id="detail-modal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 p-4">
    <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl relative max-h-[90vh] overflow-y-auto">
      <button id="close-modal" type="button" class="absolute top-4 right-4 text-slate-400 hover:text-slate-700 text-xl leading-none">×</button>
      <div id="modal-content"></div>
    </div>
  </div>

  <script>
    // ★ 실제 GitHub Pages 주소가 생기면 아래 URL만 수정하세요.
    // 예: 'https://내아이디.github.io/저장소이름/data.json'
    const DATA_URL = '';

    // 2026-12-29 기준 기본 내장 데이터 (DATA_URL 연결 전/실패 시 자동 표시)
    const FALLBACK_NOTICES = [
      {
        id: "LH-20261229-01",
        agency: "LH",
        category: "공공임대",
        type: "행복주택",
        region: "경기 용인시 기흥구",
        title: "용인영덕·기흥 일대 행복주택 예비입주자 추가모집",
        status: "접수중",
        startDate: "2026-12-28",
        endDate: "2026-12-31",
        supplyScale: "120세대",
        price: "보증금 3,400만~6,200만원 / 월 14만~26만원",
        note: "대학생·청년·신혼부부 계층별 소득·자산 기준 적용",
        url: "https://apply.lh.or.kr/"
      },
      {
        id: "SH-20261229-02",
        agency: "SH",
        category: "공공임대",
        type: "청년안심주택",
        region: "서울 마포구",
        title: "서울 역세권 청년안심주택 공공임대 입주자 모집",
        status: "공고중",
        startDate: "2026-12-29",
        endDate: "2027-01-04",
        supplyScale: "215세대",
        price: "보증금 4,500만~9,000만원 / 월 18만~38만원",
        note: "무주택 청년 및 신혼부부 대상, 역세권 초근접",
        url: "https://www.i-sh.co.kr/"
      },
      {
        id: "AH-20261229-03",
        agency: "청약홈",
        category: "민간분양",
        type: "민간분양(아파트)",
        region: "서울 서초구",
        title: "디에이치 반포 124 (현대건설) 사전안내·모집공고",
        status: "공고중",
        startDate: "2027-01-04",
        endDate: "2027-01-07",
        supplyScale: "620세대",
        price: "분양가 상한제 적용 예정 (공고문 참조)",
        note: "특별공급/1순위 일정 및 전매제한·거주의무 공고문 확인",
        url: "https://www.applyhome.co.kr/"
      },
      {
        id: "GH-20261229-04",
        agency: "GH",
        category: "공공분양",
        type: "공공분양",
        region: "경기 화성시 동탄구",
        title: "동탄2신도시 공공분양 잔여세대 입주자 모집",
        status: "접수중",
        startDate: "2026-12-27",
        endDate: "2026-12-30",
        supplyScale: "48세대",
        price: "전용 84㎡ 기준 5억 후반대~6억 초반대",
        note: "무주택 세대구성원 및 청약통장 납입횟수 기준 확인",
        url: "https://apply.gh.or.kr/"
      },
      {
        id: "AH-20261229-05",
        agency: "청약홈",
        category: "민간분양",
        type: "무순위/줍줍",
        region: "경기 수원시 영통구",
        title: "영통구 원천·광교 생활권 아파트 무순위 사후접수",
        status: "접수중",
        startDate: "2026-12-29",
        endDate: "2026-12-30",
        supplyScale: "3세대",
        price: "전용 84㎡ 기준 7억 후반대",
        note: "국내 거주 성년자 대상(세부 조건 공고문 참조)",
        url: "https://www.applyhome.co.kr/"
      },
      {
        id: "LH-20261229-06",
        agency: "LH",
        category: "공공임대",
        type: "국민임대",
        region: "경기 용인시 처인구",
        title: "용인 플랫폼시티 인근 국민임대 예비입주자 정기모집",
        status: "공고중",
        startDate: "2026-12-29",
        endDate: "2027-01-08",
        supplyScale: "340세대",
        price: "보증금 2,100만~4,800만원 / 월 12만~25만원",
        note: "전년도 도시근로자 가구원수별 월평균소득 기준 충족 필요",
        url: "https://apply.lh.or.kr/"
      }
    ];

    let allNotices = [];
    let currentCat = 'ALL';
    let showBookmarksOnly = false;
    let bookmarkedIds = JSON.parse(localStorage.getItem('housingBookmarks') || '[]');

    const AGENCY_STYLE = {
      LH: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      SH: 'bg-blue-50 text-blue-700 border-blue-200',
      GH: 'bg-amber-50 text-amber-700 border-amber-200',
      iH: 'bg-indigo-50 text-indigo-700 border-indigo-200',
      '청약홈': 'bg-purple-50 text-purple-700 border-purple-200'
    };

    function getDDayInfo(endDateStr) {
      if (!endDateStr) return { text: '일정확인', days: 999, urgent: false, closed: false };
      const end = new Date(`${endDateStr}T23:59:59+09:00`);
      const now = new Date();
      const diff = Math.floor((end - now) / (1000 * 60 * 60 * 24));
      if (diff < 0) return { text: '마감', days: diff, urgent: false, closed: true };
      if (diff === 0) return { text: 'D-DAY', days: 0, urgent: true, closed: false };
      return { text: `D-${diff}`, days: diff, urgent: diff <= 3, closed: false };
    }

    async function loadNotices() {
      const updatedEl = document.getElementById('last-updated');
      const sourceBadge = document.getElementById('data-source-badge');

      if (DATA_URL && DATA_URL.startsWith('http')) {
        try {
          const res = await fetch(`${DATA_URL}?t=${Date.now()}`, { mode: 'cors', cache: 'no-store' });
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          const payload = await res.json();
          allNotices = payload.notices || [];
          updatedEl.textContent = payload.updatedAt
            ? `최근 업데이트: ${payload.updatedAt} (총 ${allNotices.length}건)`
            : `기준일: 2026-12-29 · 총 ${allNotices.length}건 로드 완료`;
          sourceBadge.textContent = '데이터 소스: GitHub 실시간 data.json';
          updateKPIs();
          renderNotices();
          return;
        } catch (err) {
          console.warn('원격 data.json 로드 실패, 내장 데이터로 대체합니다:', err);
        }
      }

      // 기본 내장 데이터 사용
      allNotices = FALLBACK_NOTICES;
      updatedEl.textContent = '기준일: 2026-12-29 (KST) · 내장 샘플 6건 표시 중';
      sourceBadge.textContent = '데이터 소스: 2026-12-29 내장 샘플 (DATA_URL 연결 전)';
      updateKPIs();
      renderNotices();
    }

    function updateKPIs() {
      document.getElementById('kpi-total').textContent = allNotices.length;
      document.getElementById('kpi-closing').textContent = allNotices.filter(n => getDDayInfo(n.endDate).urgent).length;
      document.getElementById('kpi-public').textContent = allNotices.filter(n => n.category !== '민간분양').length;
      document.getElementById('kpi-private').textContent = allNotices.filter(n => n.category === '민간분양').length;
      document.getElementById('bookmark-badge').textContent = bookmarkedIds.length;
    }

    function toggleBookmark(id, e) {
      if (e) e.stopPropagation();
      if (bookmarkedIds.includes(id)) {
        bookmarkedIds = bookmarkedIds.filter(x => x !== id);
      } else {
        bookmarkedIds.push(id);
      }
      localStorage.setItem('housingBookmarks', JSON.stringify(bookmarkedIds));
      updateKPIs();
      renderNotices();
    }

    function renderNotices() {
      const q = document.getElementById('search-input').value.trim().toLowerCase();
      const agency = document.getElementById('agency-filter').value;
      const type = document.getElementById('type-filter').value;
      const sort = document.getElementById('sort-filter').value;
      const container = document.getElementById('notices-container');

      let filtered = allNotices.filter(item => {
        if (currentCat === 'PUBLIC' && item.category === '민간분양') return false;
        if (currentCat === 'PRIVATE' && item.category !== '민간분양') return false;
        if (agency !== 'ALL' && item.agency !== agency) return false;
        if (type !== 'ALL' && item.type !== type) return false;
        if (showBookmarksOnly && !bookmarkedIds.includes(item.id)) return false;
        if (q) {
          const text = `${item.title} ${item.region} ${item.agency} ${item.type}`.toLowerCase();
          if (!text.includes(q)) return false;
        }
        return true;
      });

      if (sort === 'DEADLINE') {
        filtered.sort((a, b) => getDDayInfo(a.endDate).days - getDDayInfo(b.endDate).days);
      } else {
        filtered.sort((a, b) => (b.startDate || '').localeCompare(a.startDate || ''));
      }

      if (filtered.length === 0) {
        container.innerHTML = `
          <div class="col-span-full bg-white rounded-2xl border border-slate-200 p-10 text-center text-slate-500 text-sm">
            조건에 맞는 공고가 없습니다. 검색어나 필터를 조정해 보세요.
          </div>`;
        return;
      }

      container.innerHTML = filtered.map(item => {
        const dday = getDDayInfo(item.endDate);
        const badgeCls = AGENCY_STYLE[item.agency] || 'bg-slate-100 text-slate-700 border-slate-200';
        const isSaved = bookmarkedIds.includes(item.id);
        return `
          <article onclick="openModal('${item.id}')"
            class="bg-white rounded-2xl border ${dday.urgent ? 'border-rose-300 ring-1 ring-rose-100' : 'border-slate-200/80'} p-5 shadow-sm hover:shadow-md transition cursor-pointer flex flex-col justify-between gap-4">
            <div>
              <div class="flex items-center justify-between gap-2 mb-3">
                <div class="flex items-center gap-1.5 flex-wrap">
                  <span class="px-2.5 py-0.5 text-xs font-semibold rounded-full border ${badgeCls}">${item.agency}</span>
                  <span class="px-2 py-0.5 text-xs rounded-full bg-slate-100 text-slate-600">${item.type}</span>
                </div>
                <button type="button" onclick="toggleBookmark('${item.id}', event)"
                  class="text-lg leading-none ${isSaved ? 'text-amber-500' : 'text-slate-300 hover:text-amber-400'}">★</button>
              </div>
              <h2 class="font-bold text-slate-900 text-base leading-snug line-clamp-2 mb-1.5">${item.title}</h2>
              <p class="text-xs text-slate-500">${item.region} · ${item.supplyScale || '공고문 참조'}</p>
            </div>
            <div class="pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
              <span class="text-slate-500">${item.startDate || '-'} ~ ${item.endDate || '-'}</span>
              <span class="px-2 py-0.5 rounded-md font-semibold ${dday.urgent ? 'bg-rose-50 text-rose-600' : dday.closed ? 'bg-slate-100 text-slate-400' : 'bg-indigo-50 text-indigo-700'}">${dday.text}</span>
            </div>
          </article>
        `;
      }).join('');
    }

    function openModal(id) {
      const item = allNotices.find(n => n.id === id);
      if (!item) return;
      const modal = document.getElementById('detail-modal');
      const content = document.getElementById('modal-content');
      content.innerHTML = `
        <div class="flex items-center gap-2 mb-2">
          <span class="px-2.5 py-0.5 text-xs font-semibold rounded-full border ${AGENCY_STYLE[item.agency] || ''}">${item.agency}</span>
          <span class="text-xs text-slate-500">${item.category} · ${item.type}</span>
        </div>
        <h3 class="text-lg font-bold text-slate-900 mb-4 pr-6">${item.title}</h3>
        <dl class="space-y-2.5 text-sm border-t border-b border-slate-100 py-4 mb-5">
          <div class="flex justify-between gap-4"><dt class="text-slate-500 shrink-0">지역</dt><dd class="font-medium text-slate-800 text-right">${item.region}</dd></div>
          <div class="flex justify-between gap-4"><dt class="text-slate-500 shrink-0">공급 규모</dt><dd class="font-medium text-slate-800 text-right">${item.supplyScale || '공고문 참조'}</dd></div>
          <div class="flex justify-between gap-4"><dt class="text-slate-500 shrink-0">접수 기간</dt><dd class="font-medium text-slate-800 text-right">${item.startDate || '-'} ~ ${item.endDate || '-'}</dd></div>
          <div class="flex justify-between gap-4"><dt class="text-slate-500 shrink-0">분양가/임대조건</dt><dd class="font-medium text-slate-800 text-right">${item.price || '공고문 참조'}</dd></div>
          <div class="pt-2"><dt class="text-slate-500 mb-1">안내</dt><dd class="text-slate-700 bg-slate-50 p-3 rounded-xl text-xs leading-relaxed">${item.note || '세부 자격 요건은 공식 공고문을 확인하세요.'}</dd></div>
        </dl>
        <a href="${item.url || '#'}" target="_blank" rel="noopener noreferrer"
          class="block w-full text-center py-2.5 rounded-xl bg-slate-900 text-white text-sm font-semibold hover:bg-slate-800 transition">
          공식 사이트에서 공고 확인하기 ↗
        </a>
      `;
      modal.classList.remove('hidden');
      modal.classList.add('flex');
    }

    document.getElementById('close-modal').addEventListener('click', () => {
      const modal = document.getElementById('detail-modal');
      modal.classList.add('hidden');
      modal.classList.remove('flex');
    });

    document.getElementById('detail-modal').addEventListener('click', (e) => {
      if (e.target.id === 'detail-modal') {
        e.currentTarget.classList.add('hidden');
        e.currentTarget.classList.remove('flex');
      }
    });

    document.querySelectorAll('.cat-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        currentCat = btn.dataset.cat;
        document.querySelectorAll('.cat-btn').forEach(b => {
          b.className = 'cat-btn px-3.5 py-1.5 rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-100';
        });
        btn.className = 'cat-btn px-3.5 py-1.5 rounded-lg text-sm font-semibold bg-slate-900 text-white';
        renderNotices();
      });
    });

    document.getElementById('bookmark-toggle').addEventListener('click', (e) => {
      showBookmarksOnly = !showBookmarksOnly;
      e.currentTarget.classList.toggle('bg-amber-50', showBookmarksOnly);
      e.currentTarget.classList.toggle('border-amber-300', showBookmarksOnly);
      renderNotices();
    });

    ['search-input', 'agency-filter', 'type-filter', 'sort-filter'].forEach(id => {
      document.getElementById(id).addEventListener('input', renderNotices);
      document.getElementById(id).addEventListener('change', renderNotices);
    });

    document.addEventListener('DOMContentLoaded', loadNotices);
  </script>
</body>
</html>
