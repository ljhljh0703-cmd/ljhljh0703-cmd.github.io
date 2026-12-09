/* 작품 모음 정본 데이터 — 카드(works)와 종류별 묶음(kinds)은 이 파일만 고치면 페이지에 반영된다.
   url: 이 사이트 안이면 상대 경로, 바깥이면 https 전체 주소, 공개 페이지가 없으면 null.
   works.id = assets/collage/card-<id>.webp · sticker-<id>.webp 파일 이름과 같아야 한다.
   kinds.sticker(선택) = 카드 작품이 없는 묶음에 붙일 스티커, assets/collage/sticker-<sticker>.webp. 고친 뒤 python3 tools/check.py */
window.PORTFOLIO = {
  "works": [
    {
      "id": "08-cofathon",
      "name": "Cofathon 2026",
      "line": "판정 기준을 비개발자 담당자가 고칠 수 있게 만든 AI 연습 도구",
      "stage": "최우수 수상 · 개인 참가",
      "url": "cofathon/",
      "ink": "#c0412a"
    },
    {
      "id": "11-ax",
      "name": "인증 사회적기업 AX 전환",
      "line": "종이 서류와 노션에 흩어진 자료를 LLM 위키로 모아, 그 위에서 AI 직원이 일하게 만든 기업 AX 전환",
      "stage": "외부 협업, 실제 운영 중",
      "url": "ax-case/",
      "ink": "#1b1a17"
    },
    {
      "id": "12-legal",
      "name": "판례 검토 도구",
      "line": "이혼과 재산분할 상담에서 판례 근거를 찾고, 인용을 원문과 대조해 틀린 초안을 막는 변호사용 검토 도구",
      "stage": "시연 화면 공개, 개인",
      "url": "https://ljhljh0703-cmd.github.io/daeryun-legal-demo/",
      "ink": "#4b4ad1"
    },
    {
      "id": "10-game-ops",
      "name": "게임 운영 플랫폼",
      "line": "플레이어 제보가 그대로 개발 지시서가 되는 라이브 운영 자동화",
      "stage": "작동 데모 · 개인",
      "url": "game-ops-platform/portfolio/",
      "ink": "#207878"
    },
    {
      "id": "14-pharmacy",
      "name": "약국 운영 도구",
      "line": "외국어 상품 안내를 화장품법 기준으로 거르고, 벤더 조건과 판매 기록에서 다음 할 일을 내는 약국 운영 도구",
      "stage": "시연 화면 공개, 개인",
      "url": "pharmacy-ops/",
      "ink": "#207878"
    },
    {
      "id": "01-bookemon",
      "name": "북켓몬",
      "line": "질문의 뜻에 맞는 책만 위로 올려 엉뚱한 추천을 줄인 도서 검색·추천",
      "stage": "데모 · 오프라인 평가 완료",
      "url": "AI-Book-Curation/portfolio.html",
      "ink": "#4b4ad1",
      "role": "팀 프로젝트 · 팀장 · 기획 리드 · AI 추천 설계·평가",
      "flow": [
        "질문 입력",
        "후보 검색",
        "순위 조정",
        "책 선택"
      ]
    },
    {
      "id": "09-jelly-panic",
      "name": "지켜줘! 젤리 패닉",
      "line": "재미 규칙을 먼저 정하고, 무작위 500판으로 그 규칙을 증명한 수읽기 퍼즐 디펜스",
      "stage": "웹에서 바로 플레이",
      "url": "jelly-panic/portfolio.html",
      "ink": "#207878"
    },
    {
      "id": "07-hwigi-tower",
      "name": "회귀자는 탑을 오른다",
      "line": "적의 다음 공격을 읽고 주사위를 나눠 버티는 턴제 로그라이크, 밸런스 QA는 AI 플레이어로",
      "stage": "웹에서 바로 플레이",
      "url": "hwigi-tower-remake/portfolio/",
      "ink": "#c0412a"
    },
    {
      "id": "13-penelope",
      "name": "Penelope",
      "line": "선택 하나에 세계 속 인물이 모두 움직이는 이야기 생성 엔진",
      "stage": "공개 라이브 데모 · OpenAI Build Week 제출",
      "url": "penelope-ontology/portfolio/",
      "ink": "#4b4ad1"
    }
  ],
  "kinds": [
    {
      "ico": "work",
      "k": "#1b1a17",
      "name": "AX 전환",
      "en": "AX",
      "desc": "현장의 업무를 골라 자료를 정리하고, 그 업무에 AI 단계를 넣은 작업",
      "meta": "외부 조직과 사내 도입",
      "items": [
        {
          "name": "인증 사회적기업 AX 전환",
          "url": "ax-case/",
          "desc": "LLM 위키 구축, AI 직원 8명"
        },
        {
          "name": "위메이드엑스알 기획 지원 AI 스킬 2종",
          "url": "doc-search/",
          "desc": "문서 탐색과 발표자료, 사내 사용과 인계"
        },
        {
          "name": "약국 운영 도구",
          "url": "pharmacy-ops/",
          "desc": "상품 안내 검수, 도입 검토, 매출 병목"
        }
      ]
    },
    {
      "ico": "ai",
      "k": "#4b4ad1",
      "name": "AI 에이전트",
      "en": "AI agents",
      "desc": "AI가 도구를 골라 쓰고, 정한 기준을 넘지 않게 검사하는 작업",
      "meta": "근거 대조와 가드레일",
      "items": [
        {
          "name": "판례 검토 도구",
          "url": "https://ljhljh0703-cmd.github.io/daeryun-legal-demo/",
          "desc": "검색 방식과 에이전트 방식, 인용 원문 대조"
        },
        {
          "name": "Penelope",
          "url": "penelope-ontology/portfolio/",
          "desc": "이야기 생성 엔진, 가드레일 네 조건"
        },
        {
          "name": "QuantLeap",
          "url": "hyunsoo-bot/portfolio.html",
          "desc": "자동매매 에이전트 · 모의 실행"
        },
        {
          "name": "로켓단",
          "url": "ai-npc-social-reasoning-harness/",
          "desc": "늑대인간 게임 사회추론 실험"
        },
        {
          "name": "Agent Forge",
          "url": "agent-forge/portfolio.html",
          "desc": "아이디어 한 줄로 게임을 만드는 파이프라인"
        }
      ]
    },
    {
      "ico": "sys",
      "k": "#207878",
      "name": "서비스 배포와 운영",
      "en": "Ship and run",
      "desc": "만든 것을 배포하고, 운영하는 흐름까지 자동화한 작업",
      "meta": "매일 직접 운영 중",
      "items": [
        {
          "name": "게임 운영 플랫폼",
          "url": "game-ops-platform/portfolio/",
          "desc": "게임 버그 제보를 분류해 이슈와 답장까지 잇는 서버"
        },
        {
          "name": "Sub brain",
          "url": null,
          "desc": "여러 AI가 함께 쓰는 지식·작업 운영 체계 · 매일 운영"
        },
        {
          "name": "Vibe Design Studio",
          "url": "VDS/case.html",
          "desc": "바이브 코더용 디자인 시스템"
        },
        {
          "name": "Learning Atlas",
          "url": "learning-atlas/",
          "desc": "학습 기록 지도"
        }
      ]
    },
    {
      "ico": "ai",
      "k": "#4b4ad1",
      "name": "AI 서비스",
      "en": "AI services",
      "desc": "추천, 상담, 통역처럼 실제 쓰임을 두고 만든 AI 서비스",
      "meta": "전부 공개 페이지로 연결",
      "items": [
        {
          "name": "북켓몬",
          "url": "AI-Book-Curation/portfolio.html",
          "desc": "AI 도서 추천"
        },
        {
          "name": "알려줄고양",
          "url": "Medical-Chatbot/portfolio.html",
          "desc": "내과 자문 챗봇"
        },
        {
          "name": "StarLink",
          "url": "StarLink/portfolio.html",
          "desc": "실시간 통역 iOS 앱"
        }
      ]
    },
    {
      "ico": "game",
      "k": "#c0412a",
      "name": "게임",
      "en": "Games",
      "desc": "AI와 같이 만들고, 규칙을 먼저 정해 검증한 게임들",
      "meta": "웹·안드로이드에서 바로 실행",
      "items": [
        {
          "name": "지켜줘! 젤리 패닉",
          "url": "jelly-panic/portfolio.html",
          "desc": "수읽기 퍼즐 디펜스 · ONE store 출시"
        },
        {
          "name": "회귀자는 탑을 오른다",
          "url": "hwigi-tower-remake/portfolio/",
          "desc": "주사위 턴제 로그라이크 · 웹"
        },
        {
          "name": "Bone Trail",
          "url": "bone-trail/",
          "desc": "libGDX 로그라이크"
        },
        {
          "name": "BackRoom Level 0",
          "url": "backroom-level-0-godot/portfolio.html",
          "desc": "Godot 탐험 게임"
        }
      ]
    },
    {
      "ico": "cup",
      "k": "#c99a1a",
      "name": "대회·해커톤",
      "en": "Competitions",
      "desc": "정해진 시간 안에 문제를 다시 정하고 끝까지 낸 기록",
      "meta": "수상 1 · 제출 1",
      "items": [
        {
          "name": "Cofathon 2026 최우수 수상",
          "url": "cofathon/",
          "desc": "KRAFTON Forward Deployed Engineer 트랙 · 개인 참가"
        },
        {
          "name": "OpenAI Build Week",
          "url": "penelope-ontology/portfolio/",
          "desc": "Penelope · 이야기 생성 엔진 · 제출"
        }
      ]
    },
    {
      "ico": "work",
      "sticker": "kind-work",
      "k": "#1b1a17",
      "name": "실무 경력",
      "en": "Work",
      "desc": "제안 PM으로 시작해 AI 엔지니어 인턴까지",
      "meta": "2022 ~ 현재",
      "items": [
        {
          "name": "위메이드엑스알",
          "url": "doc-search/",
          "desc": "AI 엔지니어 인턴 · 기획 지원 AI 스킬 2종(문서 탐색·발표자료) · 2026.08~2026.11"
        },
        {
          "name": "AX 전환",
          "url": "ax-case/",
          "desc": "인증 사회적기업 · LLM 위키 구축 · AI 직원 8명"
        },
        {
          "name": "트루빈스",
          "url": null,
          "desc": "제안 PM · 2년 6개월 재직 동안 누적 매출 17억 원 · 2022~2024"
        },
        {
          "name": "기업 홍보 영상 기획",
          "url": null,
          "desc": "외주 · 진행 중"
        }
      ]
    },
    {
      "ico": "pen",
      "sticker": "kind-pen",
      "k": "#8a5a2b",
      "name": "창작·글",
      "en": "Writing",
      "desc": "소설·게임 시나리오·수기까지, 기획의 바탕이 되는 글",
      "meta": "출판 1",
      "items": [
        {
          "name": "초파리",
          "url": null,
          "desc": "장편소설 · 2024 출판"
        },
        {
          "name": "TRPG 시나리오",
          "url": null,
          "desc": "크툴루의 부름"
        },
        {
          "name": "공모전 수기·에세이",
          "url": null,
          "desc": "여러 편"
        }
      ]
    }
  ]
};
