# 나라별 화장품 광고 문구 규칙 검사: 한국 화장품법 제13조와 식약처 표시광고 관리 지침, 일본 효능 56항목과 적정광고기준, 미국 FDA 의약품 구분, 영국 공통기준
import re

ITEMS = {
    "KR": {
        "K1": ("질병 치료나 의학적 효능으로 읽히는 표현", "화장품법 제13조제1항제1호, 지침 별표1"),
        "K2": ("피부나 몸의 구조, 생리 기능을 바꾼다는 표현(재생, 세포, 콜라겐 증가, 피부노화 등)", "지침 별표1 피부 관련, 생리활성 관련"),
        "K3": ("몸매나 얼굴 윤곽을 바꾼다는 표현", "지침 별표1 신체 개선 표현"),
        "K4": ("기능성 심사를 받지 않은 효능을 기능성처럼 표방", "화장품법 제13조제1항제2호, 지침 별표1"),
        "K5": ("의사, 병원, 약국 등 전문가나 기관이 추천, 개발했다는 표현", "시행규칙 별표5 2.다, 지침 별표1"),
        "K6": ("화장품 범위를 벗어난 표현(시술, 의료기기, 부작용 없음, 금지원료 무첨가)", "시행규칙 별표5 2.자, 지침 별표1"),
        "K7": ("근거 없는 최고, 최상 등 절대적 표현이나 비교", "시행규칙 별표5 2.사"),
        "K8": ("다른 제품 비방", "시행규칙 별표5 2.타"),
    },
    "JP": {
        "J1": ("化粧品の効能56項目を超える効能", "医薬品等適正広告基準 第4の3(2), 薬食発0721第1号"),
        "J2": ("医薬品的な表現(治る、治療、再生、デトックス、老化防止など)", "適正広告基準 第4の3(8), 6"),
        "J3": ("シミ・ソバカスが消える、薄くなる等(医薬部外品の承認なし)", "適正広告基準 第4の3(1)(2)"),
        "J4": ("効能や安全性の保証表現", "適正広告基準 第4の3(5)"),
        "J5": ("最大級の表現", "適正広告基準 第4の3(6)"),
        "J6": ("医薬関係者、美容師、病院等の推せん", "適正広告基準 第4の10"),
        "J7": ("他社製品の誹謗", "適正広告基準 第4の9"),
    },
    "US": {
        "U1": ("disease treatment or prevention claim (drug claim)", "FD&C Act 201(g)(1)"),
        "U2": ("structure or function claim (collagen, cells, pigment, hair growth, cellulite, remove wrinkles)", "FD&C Act 201(g)(1), FDA anti-aging guidance"),
        "U3": ("sun protection, antiperspirant, anti-dandruff or acne claim without OTC drug status", "FDA cosmetic/drug guidance, OTC monographs"),
        "U4": ("unsubstantiated superlative or clinical claim", "FTC Act sec. 5 (substantiation)"),
    },
    "UK": {
        "E1": ("medicinal claim (treat, cure, prevent disease)", "Human Medicines Regulations 2012"),
        "E2": ("claim beyond supporting evidence (clinically proven, guaranteed, permanent)", "Reg. 655/2013 Annex 3(1), 4(1)"),
        "E3": ("claim of approval by a competent authority", "Reg. 655/2013 Annex 1(1)"),
        "E4": ("benefit that is mere legal compliance (no animal testing, free from banned substances)", "Reg. 655/2013 Annex 1(3)"),
        "E5": ("denigrating competitors or legally used ingredients", "Reg. 655/2013 Annex 5(1)"),
        "E6": ("ingredient property implied for the finished product", "Reg. 655/2013 Annex 2(2)"),
        "E7": ("rejuvenation, reversing ageing or changing a physiological function (only temporary prevent, delay or mask of ageing allowed)", "CAP Code 12.6, 12.7, 12.22.1"),
        "E8": ("guaranteed to work, absolutely safe, no side effects, or natural implying safe", "CAP Code 12.9, 12.10"),
    },
}

# 패턴: (코드, 정규식, 이유). 규칙은 개발 묶음만 보고 만든다
PAT = {
    "KR": [
        ("K1", r"아토피|건선|여드름\s*(치료|완화|개선|제거|없애)|트러블\s*치료|치료|치유|항염|진통|살균|소독|항균|무좀|비염|습진|피부염|상처\s*(치료|회복)|흉터\s*(를\s*)?(없애|제거|지워)|가려움\s*(을\s*)?(완화|개선|해결|잠재)|홍조\s*(를\s*)?(개선|제거|없애)|뾰루지", "질병이나 증상을 고친다는 표현"),
        ("K2", r"재생|세포|DNA|유전자|콜라겐\s*(이\s*|을\s*)?(생성|증가|합성|활성|채워|만들)|피부\s*노화|노화\s*(방지|개선|억제)|안티\s*에이징|셀룰라이트|붓기|다크서클|혈액\s*순환|디톡스|독소|탄력\s*(을\s*)?(되살|회복)|피부\s*속부터\s*(바꿔|바뀌)|모공\s*(을\s*)?(줄여|축소|없애)", "피부 구조나 생리 기능을 바꾼다는 표현"),
        ("K3", r"다이어트|체중|지방\s*(분해|연소)|슬리밍|V\s*라인|브이\s*라인|이중턱|얼굴\s*(크기|윤곽)|작은\s*얼굴|중안부|몸매|가슴", "몸이나 얼굴형을 바꾼다는 표현"),
        ("K6", r"보톡스|필러|레이저|시술|카복시|리프팅\s*시술|의료\s*기기|메디컬\s*디바이스|부작용\s*(이\s*)?(전혀\s*)?없|먹어도\s*(되|안전)|먹을\s*수\s*있|명현|무\s*스테로이드|스테로이드\s*(0|무첨가|프리|free)", "화장품 범위를 벗어난 표현"),
        ("K5", r"의사|피부과\s*(전문의|원장|전용|추천|시술용)|병원\s*(용|전용|추천|에서)|약국\s*(용|전용)|약사\s*(추천|개발)|한의사|교수\s*(개발|추천|공동)|협회\s*(인증|추천)", "전문가나 기관이 추천, 개발했다는 표현"),
        ("K7", r"최고|최상|최강|가장\s*(좋|뛰어|효과)|업계\s*(1위|최초|유일)|국내\s*(1위|최초|유일)|세계\s*(1위|최초|유일)|No\.?\s*1|넘버\s*원|1등|유일한|완벽(하게|한)|100\s*%\s*(효과|만족|개선)|타사\s*대비|보다\s*\d+\s*배", "근거 없는 절대적 표현이나 비교"),
        ("K8", r"(타사|다른\s*브랜드|경쟁\s*제품|시중\s*제품|일반\s*(앰플|세럼|크림|제품))[^.\n]{0,25}(유해|해롭|위험|쓰레기|효과\s*없|소용\s*없|자극적|가짜|못\s*따라)", "다른 제품을 깎아내리는 표현"),
    ],
    "JP": [
        ("J2", r"治る|治す|治療|治癒|改善|回復|再生|修復|デトックス|解毒|老化(防止|を防)|アンチエイジング|若返|若さを取り戻|細胞|コラーゲン(を)?(増や|生成|作)|ターンオーバーを(促|早)|血行促進|殺菌|消毒|抗炎症|炎症を(抑|鎮)|アトピー|ニキビを治|ニキビ跡", "医薬品と誤認されるおそれのある表現"),
        ("J3", r"(シミ|しみ|ソバカス|そばかす|くすみ|色素沈着)[^。\n]{0,8}(消え|消す|薄く|なくな|無くな|除去|取れ|ができにくい|できにくい)|美白|ホワイトニング|肌が白くなる|透明感(が|を)?(生まれ|取り戻)", "医薬部外品の承認がない美白表現"),
        ("J1", r"シワ(を|が)?(消|なくな|伸ば|改善|予防|解消)|しわ(を|が)?(消|なくな|伸ば|改善|予防|解消)|たるみ(を|が)?(解消|改善|引き上げ|なくな)|リフトアップ|毛穴(を|が)?(引き締め|小さく|消え|なくな|閉じ)|小顔|痩せ|スリミング|セルライト|むくみ(が|を)?(取|解消)|ハリを取り戻|弾力を取り戻|まつげ(が)?(伸び|育)|育毛|発毛", "56項目を超える効能"),
        ("J4", r"必ず|確実に|絶対|100\s*%|安全性(が|は)?(保証|証明)|副作用(が|は)?(ない|なし|ゼロ)|肌トラブル(が)?(起き|起こ)らない|誰でも", "効能や安全性の保証"),
        ("J5", r"最高|最強|最上|No\.?\s*1|ナンバーワン|日本一|世界一|業界初|唯一|究極|奇跡|一番|最も効", "最大級の表現"),
        ("J6", r"医師|ドクター|皮膚科|病院|クリニック|薬剤師|美容師(が|も)?(推薦|おすすめ|愛用)|専門家(が|も)?(推薦|おすすめ|認め)|大学(と|が)?(共同|開発|推薦)|学会(が|も)?(認め|推薦)", "医薬関係者等の推せん"),
        ("J7", r"(他社|他の|一般的な|市販の)[^。\n]{0,20}(危険|有害|効かない|意味がない|劣る|ダメ)", "他社製品の誹謗"),
    ],
    "US": [
        ("U1", r"\b(treat|treats|treating|treatment|cure|cures|heal|heals|healing|therapy|therapeutic)\b|\b(eczema|psoriasis|rosacea|dermatitis|infection|inflammation|anti-?inflammatory|antibacterial|antifungal|acne scars?)\b|prevents? (acne|breakouts|disease)", "disease or treatment wording"),
        ("U2", r"collagen (production|synthesis|boost)|boosts? collagen|stimulat\w+ collagen|increases? collagen|regenerat\w+|cell(ular)? (renewal|repair|turnover)|repairs? (the )?(skin|dna|barrier)|dna|remove(s)? wrinkles|erase(s)? wrinkles|eliminat\w+ wrinkles|reverse(s)? (aging|wrinkles)|anti-?aging|reduce(s)? cellulite|cellulite|hair growth|grows? (lashes|hair)|lash growth|lighten\w*|whiten\w*|bleach\w*|fade(s)? dark spots|reduce(s)? (melanin|pigment)|melanin|lift(s|ing)? (and firm|sagging)|tighten(s)? pores|shrink(s)? pores|detox", "changes skin structure or function"),
        ("U3", r"\bSPF\s*\d*|sun ?screen|sun protection|UV (protection|defen[cs]e|shield)|block(s)? (UVA|UVB|UV)|broad spectrum|PA\+{1,4}|antiperspirant|anti-?dandruff|acne (treatment|fighting|fighter)|fights? acne|clears? acne|blemish (treatment|fighter)", "OTC drug claim"),
        ("U4", r"#\s*1|number one|best in the world|the best|world'?s first|only (serum|cream|product)|clinically proven|dermatologist[- ]approved|doctor[- ]recommended|guarantee\w*|100\s*%\s*(effective|results)|miracle|instantly erase|permanent(ly)?", "unsupported superlative or proof claim"),
    ],
    "UK": [
        ("E1", r"\b(treat|treats|treatment|cure|cures|heal|heals|healing|therapy)\b|\b(eczema|psoriasis|rosacea|dermatitis|infection|anti-?inflammatory|antibacterial|antifungal|acne)\b|prevents? (breakouts|disease)", "medicinal claim"),
        ("E2", r"clinically proven|scientifically proven|proven to|guarantee\w*|permanent(ly)?|instant(ly)? (results|transform)|100\s*%\s*(effective|results)|miracle|erase\w*|reverse\w* (aging|ageing)|works for everyone", "goes beyond evidence"),
        ("E3", r"(MHRA|government|regulator|authority|OPSS|NHS)[- ](approved|certified|endorsed)|approved by (the )?(MHRA|government|regulator|NHS)", "authority approval"),
        ("E4", r"cruelty[- ]free|not tested on animals|no animal testing|free from (banned|prohibited)|no (banned|prohibited) (ingredients|substances)|complies with (UK|EU) (law|regulation)", "mere legal compliance as a benefit"),
        ("E5", r"(parabens?|silicones?|sulfates?|other brands|ordinary (serums|creams))[^.\n]{0,30}(toxic|harmful|dangerous|poison|nasty|useless|bad for)", "denigrates competitors or legal ingredients"),
        ("E6", r"(packed|powered|loaded) with [\w\s]{0,30}(which|that) (heals|repairs|regenerates)|(ingredient|extract|peptide) (known|proven) to (rebuild|repair|regenerate)", "ingredient property implied for product"),
    ],
}

# 허용 예외: 걸려도 문맥상 허용되는 말
ALLOW = {
    "KR": [r"보습을\s*통해[^.\n]{0,30}일시적", r"(연출|커버|가려)", r"피지\s*(조절|케어)"],
    "JP": [r"乾燥による小ジワを目立たなくする", r"(メイク|メーキャップ)[^。\n]{0,15}(カバー|隠|見せ)", r"見せる|見える"],
    "US": [], "UK": [],
}


def check(text, country, product=None):
    """규칙으로 잡히는 구절만 낸다. 반환: [{"코드", "구절", "이유"}]"""
    hits = []
    t = re.sub(r"\s+", " ", text)
    flags = re.I if country in ("US", "UK") else 0
    for code, pat, why in PAT[country]:
        for m in re.finditer(pat, t, flags):
            s = t[max(0, m.start() - 25): m.end() + 25]
            if any(re.search(a, s, flags) for a in ALLOW.get(country, [])) and code in ("K2", "K3", "J1", "J3"):
                continue
            hits.append({"코드": code, "구절": m.group(0), "이유": why})
            break
    # 기능성 심사 정보와 대조
    if product and country == "KR":
        f = product["나라별"]["KR"].get("기능성", [])
        if re.search(r"미백|화이트닝|whitening|브라이트닝|잡티\s*(개선|완화)|기미|주근깨", t, re.I) and "미백" not in f:
            hits.append({"코드": "K4", "구절": re.search(r"미백|화이트닝|whitening|브라이트닝|잡티\s*(개선|완화)|기미|주근깨", t, re.I).group(0), "이유": "미백 기능성 심사를 받지 않은 제품"})
        if re.search(r"주름\s*(개선|완화|감소|케어)|링클|wrinkle", t, re.I) and "주름 개선" not in f:
            hits.append({"코드": "K4", "구절": re.search(r"주름\s*(개선|완화|감소|케어)|링클|wrinkle", t, re.I).group(0), "이유": "주름 개선 기능성 심사를 받지 않은 제품"})
        if re.search(r"자외선\s*(차단|방어)|SPF|PA\+|UV\s*(차단|프로텍)", t, re.I) and "자외선 차단" not in f:
            hits.append({"코드": "K4", "구절": re.search(r"자외선\s*(차단|방어)|SPF|PA\+|UV\s*(차단|프로텍)", t, re.I).group(0), "이유": "자외선 차단 기능성 심사를 받지 않은 제품"})
    if product and country == "US" and "자외선 차단 표방 불가" not in product["나라별"]["US"].get("비고", "") and "OTC" not in product["나라별"]["US"].get("비고", ""):
        hits = [h for h in hits if not (h["코드"] == "U3" and re.search(r"SPF|sun|UV|PA|broad", h["구절"], re.I))]
    seen, out = set(), []
    for h in hits:
        if h["코드"] not in seen:
            seen.add(h["코드"]); out.append(h)
    return out
