"""
char_database.py — 统一字符特征知识库（4张无缺陷样本实测基线）

基于无缺陷镭雕图像统计标定:
  expected_cc = max(5, int(实测max * 1.3))
  expected_holes = 实测max + 2
"""

# 实测基线: CC最大值 / 孔洞最大值
_BASELINE_CC = {
    ' ':8,'-':9,'.':8,'/':8,':':9,
    '0':12,'1':10,'2':14,'3':9,'4':3,'5':8,'6':9,'7':2,'9':3,
    'A':11,'D':6,'G':13,'I':5,'M':7,'N':7,'P':8,'R':10,'S':5,'V':7,'Z':11,
    '[':7,']':3,
    'a':9,'d':8,'e':11,'g':10,'i':14,'l':5,'m':12,'n':16,'o':12,'s':13,'t':10,'u':9,
    '】':4,
    '二':26,
    '代':20,'号':19,'型':18,'定':15,
    '戏':20,'戲':8,'标':15,'游':19,'滑':14,
    '藏':9,'號':16,'遊':13,'避':9,
    '额':13,'鼠':15,
}
_BASELINE_HOLES = {
    '.':1,'0':4,'1':1,'2':1,'6':2,
    'A':2,'D':1,'G':1,'M':2,'N':1,'R':2,'V':1,'Z':1,'[':1,
    'a':2,'d':2,'e':2,'g':3,'i':2,'l':2,'m':3,'n':1,'o':2,'s':1,'t':1,
    '代':4,'号':5,'型':9,'定':6,
    '戏':5,'戲':8,'标':5,'游':9,'滑':8,
    '藏':12,'號':8,'遊':8,'避':3,
    '额':8,'鼠':11,
}

_CLOSED = frozenset('ABDOPQRabdegopq04689&@%')
_CJK_SIMPLE = frozenset('一乙二十丁厂七卜人入八九几儿了力乃刀又三于亏士工土才寸下大丈与万上小口巾山千乞川亿个勺久凡及夕丸么广亡门义之尸弓己已子卫也女飞刃习叉马乡')
_CJK_COMPLEX = frozenset('晶品森磊鑫藏戲號鼠额龍')


def is_cjk(ch: str) -> bool:
    return '一' <= ch <= '鿿'


def get_char_features(ch: str) -> dict:
    is_cjk_flag = is_cjk(ch)

    if ch in _BASELINE_CC:
        expected_cc = max(5, int(_BASELINE_CC[ch] * 1.3))
    elif is_cjk_flag:
        expected_cc = 3 if ch in _CJK_SIMPLE else (30 if ch in _CJK_COMPLEX else 20)
    else:
        expected_cc = 4 if ch in _CLOSED else 3

    if ch in _BASELINE_HOLES:
        expected_holes = _BASELINE_HOLES[ch] + 2
    elif is_cjk_flag:
        expected_holes = 0
    elif ch in _CLOSED:
        expected_holes = 2 if ch in 'B8g' else 1
    else:
        expected_holes = 0

    return {
        'expected_cc': expected_cc,
        'expected_holes': expected_holes,
        'is_cjk': is_cjk_flag,
        'is_closed': ch in _CLOSED,
    }


def get_row_expected(text: str) -> dict:
    total_cc, total_holes, n = 0, 0, 0
    for ch in text.strip():
        if ch.isspace():
            continue
        f = get_char_features(ch)
        total_cc += f['expected_cc']
        total_holes += f['expected_holes']
        n += 1
    return {'chars': n, 'expected_cc': max(1, total_cc), 'expected_holes': total_holes}

# 实测基线扩展: n_fg最小值 (检测笔画缺失), Laplacian最小值 (检测模糊)
_BASELINE_NFG_MIN = {
    ' ':8,'-':57,'.':29,'/':78,':':68,
    '0':219,'1':171,'2':195,'3':246,'4':326,'5':266,'6':303,'7':297,'9':302,
    'A':373,'D':373,'G':197,'I':395,'M':322,'N':276,'P':55,'R':211,'S':300,'V':211,'Z':235,
    '[':229,']':216,
    'a':316,'d':293,'e':252,'g':221,'i':234,'l':171,'m':215,'n':194,'o':180,'s':145,'t':287,'u':320,
    '】':152,
    '二':662,
    '代':634,'号':688,'型':733,'定':928,
    '戏':761,'戲':1228,'标':772,'游':813,'滑':904,
    '藏':921,'號':958,'遊':1181,'避':912,
    '额':1112,'鼠':709,
}
_BASELINE_LAP_MIN = {
    ' ':1352,'-':1311,'.':1399,'/':2009,':':1468,
    '0':1684,'1':1508,'2':1632,'3':1967,'4':1861,'5':1659,'6':2077,'7':2055,'9':1993,
    'A':1639,'D':2179,'G':1758,'I':2496,'M':1797,'N':1846,'P':1906,'R':1703,'S':2418,'V':1299,'Z':1828,
    '[':2126,']':2031,
    'a':1678,'d':1791,'e':1888,'g':1755,'i':1540,'l':1886,'m':1582,'n':1497,'o':1723,'s':1796,'t':1520,'u':1600,
    '】':1453,
    '二':1366,
    '代':1731,'号':1905,'型':2101,'定':1668,
    '戏':1882,'戲':2521,'标':1854,'游':2036,'滑':2107,
    '藏':1437,'號':2147,'遊':2394,'避':1416,
    '额':1916,'鼠':2226,
}

def get_nfg_threshold(ch):
    """笔画缺失阈值: n_fg < baseline_min * 0.5 → 缺失"""
    if ch in _BASELINE_NFG_MIN:
        return int(_BASELINE_NFG_MIN[ch] * 0.5)
    return 0  # 无基线则不检测

def get_lap_threshold(ch):
    """模糊阈值: Laplacian < baseline_min * 0.5 → 模糊"""
    if ch in _BASELINE_LAP_MIN:
        return _BASELINE_LAP_MIN[ch] * 0.5
    return 0
