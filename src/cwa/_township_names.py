"""Township namespaces from NLSC boundaries dated 2025-03-18.

Source: https://data.gov.tw/dataset/7441
License: https://data.gov.tw/license
"""

from collections.abc import Callable
from typing import TYPE_CHECKING, ClassVar, NamedTuple

if TYPE_CHECKING:
    from .locations import Township


class _CHANGHUA(NamedTuple):
    CHANGHUA: "Township"
    LUKANG: "Township"
    HEMEI: "Township"
    XIANXI: "Township"
    SHENGANG: "Township"
    FUXING: "Township"
    XIUSHUI: "Township"
    HUATAN: "Township"
    FENYUAN: "Township"
    YUANLIN: "Township"
    XIHU: "Township"
    TIANZHONG: "Township"
    DACUN: "Township"
    PUYAN: "Township"
    PUXIN: "Township"
    YONGJING: "Township"
    SHETOU: "Township"
    ERSHUI: "Township"
    BEIDOU: "Township"
    ERLIN: "Township"
    TIANWEI: "Township"
    PITOU: "Township"
    FANGYUAN: "Township"
    DACHENG: "Township"
    ZHUTANG: "Township"
    XIZHOU: "Township"


class _CHIAYI_CITY(NamedTuple):
    EAST: "Township"
    WEST: "Township"


class _CHIAYI_COUNTY(NamedTuple):
    TAIBAO: "Township"
    PUZI: "Township"
    BUDAI: "Township"
    DALIN: "Township"
    MINXIONG: "Township"
    XIKOU: "Township"
    XINGANG: "Township"
    LIUJIAO: "Township"
    DONGSHI: "Township"
    YIZHU: "Township"
    LUCAO: "Township"
    SHUISHANG: "Township"
    ZHONGPU: "Township"
    ZHUQI: "Township"
    MEISHAN: "Township"
    FANLU: "Township"
    DAPU: "Township"
    ALISHAN: "Township"


class _HSINCHU_CITY(NamedTuple):
    EAST: "Township"
    NORTH: "Township"
    XIANGSHAN: "Township"


class _HSINCHU_COUNTY(NamedTuple):
    ZHUBEI: "Township"
    ZHUDONG: "Township"
    XINPU: "Township"
    GUANXI: "Township"
    HUKOU: "Township"
    XINFENG: "Township"
    QIONGLIN: "Township"
    HENGSHAN: "Township"
    BEIPU: "Township"
    BAOSHAN: "Township"
    EMEI: "Township"
    JIANSHI: "Township"
    WUFENG: "Township"


class _HUALIEN(NamedTuple):
    HUALIEN: "Township"
    FENGLIN: "Township"
    YULI: "Township"
    XINCHENG: "Township"
    JI_AN: "Township"
    SHOUFENG: "Township"
    GUANGFU: "Township"
    FENGBIN: "Township"
    RUISUI: "Township"
    FULI: "Township"
    XIULIN: "Township"
    WANRONG: "Township"
    ZHUOXI: "Township"


class _KAOHSIUNG(NamedTuple):
    YANCHENG: "Township"
    GUSHAN: "Township"
    ZUOYING: "Township"
    NANZI: "Township"
    SANMIN: "Township"
    XINXING: "Township"
    QIANJIN: "Township"
    LINGYA: "Township"
    QIANZHEN: "Township"
    QIJIN: "Township"
    XIAOGANG: "Township"
    FENGSHAN: "Township"
    LINYUAN: "Township"
    DALIAO: "Township"
    DASHU: "Township"
    DASHE: "Township"
    RENWU: "Township"
    NIAOSONG: "Township"
    GANGSHAN: "Township"
    QIAOTOU: "Township"
    YANCHAO: "Township"
    TIANLIAO: "Township"
    ALIAN: "Township"
    LUZHU: "Township"
    HUNEI: "Township"
    QIEDING: "Township"
    YONG_AN: "Township"
    MITUO: "Township"
    ZIGUAN: "Township"
    QISHAN: "Township"
    MEINONG: "Township"
    LIUGUI: "Township"
    JIAXIAN: "Township"
    SHANLIN: "Township"
    NEIMEN: "Township"
    MAOLIN: "Township"
    TAOYUAN: "Township"
    NAMAXIA: "Township"


class _KEELUNG(NamedTuple):
    ZHONGZHENG: "Township"
    QIDU: "Township"
    NUANNUAN: "Township"
    REN_AI: "Township"
    ZHONGSHAN: "Township"
    ANLE: "Township"
    XINYI: "Township"


class _KINMEN(NamedTuple):
    JINCHENG: "Township"
    JINSHA: "Township"
    JINHU: "Township"
    JINNING: "Township"
    LIEYU: "Township"
    WUQIU: "Township"


class _LIENCHIANG(NamedTuple):
    NANGAN: "Township"
    BEIGAN: "Township"
    JUGUANG: "Township"
    DONGYIN: "Township"


class _MIAOLI(NamedTuple):
    MIAOLI: "Township"
    YUANLI: "Township"
    TONGXIAO: "Township"
    ZHUNAN: "Township"
    TOUFEN: "Township"
    HOULONG: "Township"
    ZHUOLAN: "Township"
    DAHU: "Township"
    GONGGUAN: "Township"
    TONGLUO: "Township"
    NANZHUANG: "Township"
    TOUWU: "Township"
    SANYI: "Township"
    XIHU: "Township"
    ZAOQIAO: "Township"
    SANWAN: "Township"
    SHITAN: "Township"
    TAI_AN: "Township"


class _NANTOU(NamedTuple):
    NANTOU: "Township"
    PULI: "Township"
    CAOTUN: "Township"
    ZHUSHAN: "Township"
    JIJI: "Township"
    MINGJIAN: "Township"
    LUGU: "Township"
    ZHONGLIAO: "Township"
    YUCHI: "Township"
    GUOXING: "Township"
    SHUILI: "Township"
    XINYI: "Township"
    REN_AI: "Township"


class _NEW_TAIPEI(NamedTuple):
    BANQIAO: "Township"
    SANCHONG: "Township"
    ZHONGHE: "Township"
    YONGHE: "Township"
    XINZHUANG: "Township"
    XINDIAN: "Township"
    SHULIN: "Township"
    YINGGE: "Township"
    SANXIA: "Township"
    TAMSUI: "Township"
    XIZHI: "Township"
    RUIFANG: "Township"
    TUCHENG: "Township"
    LUZHOU: "Township"
    WUGU: "Township"
    TAISHAN: "Township"
    LINKOU: "Township"
    SHENKENG: "Township"
    SHIDING: "Township"
    PINGLIN: "Township"
    SANZHI: "Township"
    SHIMEN: "Township"
    BALI: "Township"
    PINGXI: "Township"
    SHUANGXI: "Township"
    GONGLIAO: "Township"
    JINSHAN: "Township"
    WANLI: "Township"
    WULAI: "Township"


class _PENGHU(NamedTuple):
    MAGONG: "Township"
    HUXI: "Township"
    BAISHA: "Township"
    XIYU: "Township"
    WANG_AN: "Township"
    QIMEI: "Township"


class _PINGTUNG(NamedTuple):
    PINGTUNG: "Township"
    CHAOZHOU: "Township"
    DONGGANG: "Township"
    HENGCHUN: "Township"
    WANDAN: "Township"
    CHANGZHI: "Township"
    LINLUO: "Township"
    JIURU: "Township"
    LIGANG: "Township"
    YANPU: "Township"
    GAOSHU: "Township"
    WANLUAN: "Township"
    NEIPU: "Township"
    ZHUTIAN: "Township"
    XINPI: "Township"
    FANGLIAO: "Township"
    XINYUAN: "Township"
    KANDING: "Township"
    LINBIAN: "Township"
    NANZHOU: "Township"
    JIADONG: "Township"
    LIUQIU: "Township"
    CHECHENG: "Township"
    MANZHOU: "Township"
    FANGSHAN: "Township"
    SANDIMEN: "Township"
    WUTAI: "Township"
    MAJIA: "Township"
    TAIWU: "Township"
    LAIYI: "Township"
    CHUNRI: "Township"
    SHIZI: "Township"
    MUDAN: "Township"


class _TAICHUNG(NamedTuple):
    CENTRAL: "Township"
    EAST: "Township"
    SOUTH: "Township"
    WEST: "Township"
    NORTH: "Township"
    XITUN: "Township"
    NANTUN: "Township"
    BEITUN: "Township"
    FENGYUAN: "Township"
    DONGSHI: "Township"
    DAJIA: "Township"
    QINGSHUI: "Township"
    SHALU: "Township"
    WUQI: "Township"
    HOULI: "Township"
    SHENGANG: "Township"
    TANZI: "Township"
    DAYA: "Township"
    XINSHE: "Township"
    SHIGANG: "Township"
    WAIPU: "Township"
    DA_AN: "Township"
    WURI: "Township"
    DADU: "Township"
    LONGJING: "Township"
    WUFENG: "Township"
    TAIPING: "Township"
    DALI: "Township"
    HEPING: "Township"


class _TAINAN(NamedTuple):
    XINYING: "Township"
    YANSHUI: "Township"
    BAIHE: "Township"
    LIUYING: "Township"
    HOUBI: "Township"
    DONGSHAN: "Township"
    MADOU: "Township"
    XIAYING: "Township"
    LIUJIA: "Township"
    GUANTIAN: "Township"
    DANEI: "Township"
    JIALI: "Township"
    XUEJIA: "Township"
    XIGANG: "Township"
    QIGU: "Township"
    JIANGJUN: "Township"
    BEIMEN: "Township"
    XINHUA: "Township"
    SHANHUA: "Township"
    XINSHI: "Township"
    ANDING: "Township"
    SHANSHANG: "Township"
    YUJING: "Township"
    NANXI: "Township"
    NANHUA: "Township"
    ZUOZHEN: "Township"
    RENDE: "Township"
    GUIREN: "Township"
    GUANMIAO: "Township"
    LONGQI: "Township"
    YONGKANG: "Township"
    EAST: "Township"
    SOUTH: "Township"
    NORTH: "Township"
    ANNAN: "Township"
    ANPING: "Township"
    WEST_CENTRAL: "Township"


class _TAIPEI(NamedTuple):
    SONGSHAN: "Township"
    XINYI: "Township"
    DA_AN: "Township"
    ZHONGSHAN: "Township"
    ZHONGZHENG: "Township"
    DATONG: "Township"
    WANHUA: "Township"
    WENSHAN: "Township"
    NANGANG: "Township"
    NEIHU: "Township"
    SHILIN: "Township"
    BEITOU: "Township"


class _TAITUNG(NamedTuple):
    TAITUNG: "Township"
    CHENGGONG: "Township"
    GUANSHAN: "Township"
    BEINAN: "Township"
    LUYE: "Township"
    CHISHANG: "Township"
    DONGHE: "Township"
    CHANGBIN: "Township"
    TAIMALI: "Township"
    DAWU: "Township"
    L_DAO: "Township"
    HAIDUAN: "Township"
    YANPING: "Township"
    JINFENG: "Township"
    DAREN: "Township"
    LANYU: "Township"


class _TAOYUAN(NamedTuple):
    TAOYUAN: "Township"
    ZHONGLI: "Township"
    DAXI: "Township"
    YANGMEI: "Township"
    LUZHU: "Township"
    DAYUAN: "Township"
    GUISHAN: "Township"
    BADE: "Township"
    LONGTAN: "Township"
    PINGZHEN: "Township"
    XINWU: "Township"
    GUANYIN: "Township"
    FUXING: "Township"


class _YILAN(NamedTuple):
    YILAN: "Township"
    LUODONG: "Township"
    SU_AO: "Township"
    TOUCHENG: "Township"
    JIAOXI: "Township"
    ZHUANGWEI: "Township"
    YUANSHAN: "Township"
    DONGSHAN: "Township"
    WUJIE: "Township"
    SANXING: "Township"
    DATONG: "Township"
    NAN_AO: "Township"


class _YUNLIN(NamedTuple):
    DOULIU: "Township"
    DOUNAN: "Township"
    HUWEI: "Township"
    XILUO: "Township"
    TUKU: "Township"
    BEIGANG: "Township"
    GUKENG: "Township"
    DAPI: "Township"
    CITONG: "Township"
    LINNEI: "Township"
    ERLUN: "Township"
    LUNBEI: "Township"
    MAILIAO: "Township"
    DONGSHI: "Township"
    BAOZHONG: "Township"
    TAIXI: "Township"
    YUANCHANG: "Township"
    SIHU: "Township"
    KOUHU: "Township"
    SHUILIN: "Township"


class TownshipNamespaces:
    __slots__ = ()

    CHANGHUA: ClassVar[_CHANGHUA]
    CHIAYI_CITY: ClassVar[_CHIAYI_CITY]
    CHIAYI_COUNTY: ClassVar[_CHIAYI_COUNTY]
    HSINCHU_CITY: ClassVar[_HSINCHU_CITY]
    HSINCHU_COUNTY: ClassVar[_HSINCHU_COUNTY]
    HUALIEN: ClassVar[_HUALIEN]
    KAOHSIUNG: ClassVar[_KAOHSIUNG]
    KEELUNG: ClassVar[_KEELUNG]
    KINMEN: ClassVar[_KINMEN]
    LIENCHIANG: ClassVar[_LIENCHIANG]
    MIAOLI: ClassVar[_MIAOLI]
    NANTOU: ClassVar[_NANTOU]
    NEW_TAIPEI: ClassVar[_NEW_TAIPEI]
    PENGHU: ClassVar[_PENGHU]
    PINGTUNG: ClassVar[_PINGTUNG]
    TAICHUNG: ClassVar[_TAICHUNG]
    TAINAN: ClassVar[_TAINAN]
    TAIPEI: ClassVar[_TAIPEI]
    TAITUNG: ClassVar[_TAITUNG]
    TAOYUAN: ClassVar[_TAOYUAN]
    YILAN: ClassVar[_YILAN]
    YUNLIN: ClassVar[_YUNLIN]


def install_namespaces(
    cls: type["Township"],
    township: Callable[[str, str, str, float, float], "Township"],
) -> tuple["Township", ...]:
    cls.CHANGHUA = _CHANGHUA(
        township("CHANGHUA", "10007010", "彰化市", 24.075856, 120.559476),
        township("CHANGHUA", "10007020", "鹿港鎮", 24.083391, 120.432698),
        township("CHANGHUA", "10007030", "和美鎮", 24.118910, 120.513681),
        township("CHANGHUA", "10007040", "線西鄉", 24.139963, 120.444707),
        township("CHANGHUA", "10007050", "伸港鄉", 24.169634, 120.472857),
        township("CHANGHUA", "10007060", "福興鄉", 24.026811, 120.431180),
        township("CHANGHUA", "10007070", "秀水鄉", 24.034323, 120.504068),
        township("CHANGHUA", "10007080", "花壇鄉", 24.029161, 120.559751),
        township("CHANGHUA", "10007090", "芬園鄉", 23.999454, 120.622828),
        township("CHANGHUA", "10007100", "員林市", 23.956830, 120.596440),
        township("CHANGHUA", "10007110", "溪湖鎮", 23.951767, 120.481336),
        township("CHANGHUA", "10007120", "田中鎮", 23.857180, 120.595820),
        township("CHANGHUA", "10007130", "大村鄉", 23.992218, 120.558763),
        township("CHANGHUA", "10007140", "埔鹽鄉", 23.992705, 120.459296),
        township("CHANGHUA", "10007150", "埔心鄉", 23.955984, 120.539039),
        township("CHANGHUA", "10007160", "永靖鄉", 23.918369, 120.541952),
        township("CHANGHUA", "10007170", "社頭鄉", 23.905876, 120.600697),
        township("CHANGHUA", "10007180", "二水鄉", 23.813761, 120.622973),
        township("CHANGHUA", "10007190", "北斗鎮", 23.867942, 120.533604),
        township("CHANGHUA", "10007200", "二林鎮", 23.926087, 120.413619),
        township("CHANGHUA", "10007210", "田尾鄉", 23.897733, 120.530001),
        township("CHANGHUA", "10007220", "埤頭鄉", 23.878561, 120.475002),
        township("CHANGHUA", "10007230", "芳苑鄉", 23.962700, 120.347059),
        township("CHANGHUA", "10007240", "大城鄉", 23.869200, 120.283626),
        township("CHANGHUA", "10007250", "竹塘鄉", 23.854083, 120.406277),
        township("CHANGHUA", "10007260", "溪州鄉", 23.832180, 120.521983),
    )
    cls.CHIAYI_CITY = _CHIAYI_CITY(
        township("CHIAYI_CITY", "10020010", "東區", 23.480920, 120.475608),
        township("CHIAYI_CITY", "10020020", "西區", 23.474788, 120.424427),
    )
    cls.CHIAYI_COUNTY = _CHIAYI_COUNTY(
        township("CHIAYI_COUNTY", "10010010", "太保市", 23.472741, 120.344523),
        township("CHIAYI_COUNTY", "10010020", "朴子市", 23.443059, 120.241601),
        township("CHIAYI_COUNTY", "10010030", "布袋鎮", 23.381433, 120.190687),
        township("CHIAYI_COUNTY", "10010040", "大林鎮", 23.593001, 120.491057),
        township("CHIAYI_COUNTY", "10010050", "民雄鄉", 23.541658, 120.439706),
        township("CHIAYI_COUNTY", "10010060", "溪口鄉", 23.597143, 120.394276),
        township("CHIAYI_COUNTY", "10010070", "新港鄉", 23.549075, 120.341838),
        township("CHIAYI_COUNTY", "10010080", "六腳鄉", 23.516003, 120.276301),
        township("CHIAYI_COUNTY", "10010090", "東石鄉", 23.459692, 120.182475),
        township("CHIAYI_COUNTY", "10010100", "義竹鄉", 23.348820, 120.223128),
        township("CHIAYI_COUNTY", "10010110", "鹿草鄉", 23.406803, 120.309530),
        township("CHIAYI_COUNTY", "10010120", "水上鄉", 23.426198, 120.422523),
        township("CHIAYI_COUNTY", "10010130", "中埔鄉", 23.399249, 120.549895),
        township("CHIAYI_COUNTY", "10010140", "竹崎鄉", 23.501463, 120.598392),
        township("CHIAYI_COUNTY", "10010150", "梅山鄉", 23.547523, 120.676739),
        township("CHIAYI_COUNTY", "10010160", "番路鄉", 23.418952, 120.632889),
        township("CHIAYI_COUNTY", "10010170", "大埔鄉", 23.290974, 120.583624),
        township("CHIAYI_COUNTY", "10010180", "阿里山鄉", 23.449600, 120.785331),
    )
    cls.HSINCHU_CITY = _HSINCHU_CITY(
        township("HSINCHU_CITY", "10018010", "東區", 24.787631, 120.992081),
        township("HSINCHU_CITY", "10018020", "北區", 24.819672, 120.959525),
        township("HSINCHU_CITY", "10018030", "香山區", 24.770555, 120.926713),
    )
    cls.HSINCHU_COUNTY = _HSINCHU_COUNTY(
        township("HSINCHU_COUNTY", "10004010", "竹北市", 24.832711, 120.994383),
        township("HSINCHU_COUNTY", "10004020", "竹東鎮", 24.721036, 121.086388),
        township("HSINCHU_COUNTY", "10004030", "新埔鎮", 24.836842, 121.077073),
        township("HSINCHU_COUNTY", "10004040", "關西鎮", 24.784809, 121.185300),
        township("HSINCHU_COUNTY", "10004050", "湖口鄉", 24.896348, 121.053895),
        township("HSINCHU_COUNTY", "10004060", "新豐鄉", 24.903924, 120.991091),
        township("HSINCHU_COUNTY", "10004070", "芎林鄉", 24.768940, 121.097747),
        township("HSINCHU_COUNTY", "10004080", "橫山鄉", 24.705869, 121.147074),
        township("HSINCHU_COUNTY", "10004090", "北埔鄉", 24.672597, 121.060859),
        township("HSINCHU_COUNTY", "10004100", "寶山鄉", 24.742321, 121.003428),
        township("HSINCHU_COUNTY", "10004110", "峨眉鄉", 24.672401, 121.007922),
        township("HSINCHU_COUNTY", "10004120", "尖石鄉", 24.596335, 121.295405),
        township("HSINCHU_COUNTY", "10004130", "五峰鄉", 24.584135, 121.139461),
    )
    cls.HUALIEN = _HUALIEN(
        township("HUALIEN", "10015010", "花蓮市", 23.995111, 121.603823),
        township("HUALIEN", "10015020", "鳳林鎮", 23.746182, 121.469576),
        township("HUALIEN", "10015030", "玉里鎮", 23.378547, 121.357212),
        township("HUALIEN", "10015040", "新城鄉", 24.071551, 121.611993),
        township("HUALIEN", "10015050", "吉安鄉", 23.954825, 121.563216),
        township("HUALIEN", "10015060", "壽豐鄉", 23.839624, 121.519834),
        township("HUALIEN", "10015070", "光復鄉", 23.648881, 121.443882),
        township("HUALIEN", "10015080", "豐濱鄉", 23.589549, 121.477682),
        township("HUALIEN", "10015090", "瑞穗鄉", 23.520299, 121.426750),
        township("HUALIEN", "10015100", "富里鄉", 23.198695, 121.296390),
        township("HUALIEN", "10015110", "秀林鄉", 24.094406, 121.466310),
        township("HUALIEN", "10015120", "萬榮鄉", 23.696241, 121.323009),
        township("HUALIEN", "10015130", "卓溪鄉", 23.379637, 121.155189),
    )
    cls.KAOHSIUNG = _KAOHSIUNG(
        township("KAOHSIUNG", "64000010", "鹽埕區", 22.624643, 120.283568),
        township("KAOHSIUNG", "64000020", "鼓山區", 22.642624, 120.267597),
        township("KAOHSIUNG", "64000030", "左營區", 22.682056, 120.293254),
        township("KAOHSIUNG", "64000040", "楠梓區", 22.724956, 120.297868),
        township("KAOHSIUNG", "64000050", "三民區", 22.655803, 120.323214),
        township("KAOHSIUNG", "64000060", "新興區", 22.628457, 120.306639),
        township("KAOHSIUNG", "64000070", "前金區", 22.627014, 120.293087),
        township("KAOHSIUNG", "64000080", "苓雅區", 22.623067, 120.325709),
        township("KAOHSIUNG", "64000090", "前鎮區", 22.588713, 120.308155),
        township("KAOHSIUNG", "64000100", "旗津區", 22.582388, 120.288857),
        township("KAOHSIUNG", "64000110", "小港區", 22.544262, 120.352459),
        township("KAOHSIUNG", "64000120", "鳳山區", 22.616031, 120.353114),
        township("KAOHSIUNG", "64000130", "林園區", 22.503071, 120.391897),
        township("KAOHSIUNG", "64000140", "大寮區", 22.592052, 120.408055),
        township("KAOHSIUNG", "64000150", "大樹區", 22.710376, 120.426159),
        township("KAOHSIUNG", "64000160", "大社區", 22.737733, 120.362719),
        township("KAOHSIUNG", "64000170", "仁武區", 22.705506, 120.361885),
        township("KAOHSIUNG", "64000180", "鳥松區", 22.667144, 120.368407),
        township("KAOHSIUNG", "64000190", "岡山區", 22.803940, 120.292993),
        township("KAOHSIUNG", "64000200", "橋頭區", 22.753028, 120.299785),
        township("KAOHSIUNG", "64000210", "燕巢區", 22.789397, 120.371618),
        township("KAOHSIUNG", "64000220", "田寮區", 22.865546, 120.397608),
        township("KAOHSIUNG", "64000230", "阿蓮區", 22.869749, 120.328641),
        township("KAOHSIUNG", "64000240", "路竹區", 22.859252, 120.262405),
        township("KAOHSIUNG", "64000250", "湖內區", 22.894738, 120.225235),
        township("KAOHSIUNG", "64000260", "茄萣區", 22.885156, 120.196863),
        township("KAOHSIUNG", "64000270", "永安區", 22.825079, 120.230531),
        township("KAOHSIUNG", "64000280", "彌陀區", 22.774199, 120.244344),
        township("KAOHSIUNG", "64000290", "梓官區", 22.744673, 120.257542),
        township("KAOHSIUNG", "64000300", "旗山區", 22.875974, 120.474393),
        township("KAOHSIUNG", "64000310", "美濃區", 22.905881, 120.554605),
        township("KAOHSIUNG", "64000320", "六龜區", 23.002189, 120.648320),
        township("KAOHSIUNG", "64000330", "甲仙區", 23.122477, 120.628569),
        township("KAOHSIUNG", "64000340", "杉林區", 22.986757, 120.571303),
        township("KAOHSIUNG", "64000350", "內門區", 22.956848, 120.471840),
        township("KAOHSIUNG", "64000360", "茂林區", 22.918809, 120.751085),
        township("KAOHSIUNG", "64000370", "桃源區", 23.223343, 120.830925),
        township("KAOHSIUNG", "64000380", "那瑪夏區", 23.270041, 120.703628),
    )
    cls.KEELUNG = _KEELUNG(
        township("KEELUNG", "10017010", "中正區", 25.142930, 121.764490),
        township("KEELUNG", "10017020", "七堵區", 25.105412, 121.688547),
        township("KEELUNG", "10017030", "暖暖區", 25.083028, 121.743046),
        township("KEELUNG", "10017040", "仁愛區", 25.120845, 121.743770),
        township("KEELUNG", "10017050", "中山區", 25.148070, 121.735428),
        township("KEELUNG", "10017060", "安樂區", 25.144076, 121.700075),
        township("KEELUNG", "10017070", "信義區", 25.127581, 121.773978),
    )
    cls.KINMEN = _KINMEN(
        township("KINMEN", "09020010", "金城鎮", 24.415220, 118.304709),
        township("KINMEN", "09020020", "金沙鎮", 24.490401, 118.418601),
        township("KINMEN", "09020030", "金湖鎮", 24.442917, 118.416967),
        township("KINMEN", "09020040", "金寧鄉", 24.453509, 118.331030),
        township("KINMEN", "09020050", "烈嶼鄉", 24.430587, 118.242328),
        township("KINMEN", "09020060", "烏坵鄉", 24.992404, 119.451981),
    )
    cls.LIENCHIANG = _LIENCHIANG(
        township("LIENCHIANG", "09007010", "南竿鄉", 26.156558, 119.949090),
        township("LIENCHIANG", "09007020", "北竿鄉", 26.215222, 119.972350),
        township("LIENCHIANG", "09007030", "莒光鄉", 25.959820, 119.974527),
        township("LIENCHIANG", "09007040", "東引鄉", 26.369832, 120.497056),
    )
    cls.MIAOLI = _MIAOLI(
        township("MIAOLI", "10005010", "苗栗市", 24.558918, 120.814485),
        township("MIAOLI", "10005020", "苑裡鎮", 24.409205, 120.691861),
        township("MIAOLI", "10005030", "通霄鎮", 24.489162, 120.714072),
        township("MIAOLI", "10005040", "竹南鎮", 24.694368, 120.865249),
        township("MIAOLI", "10005050", "頭份市", 24.669239, 120.912104),
        township("MIAOLI", "10005060", "後龍鎮", 24.616874, 120.783397),
        township("MIAOLI", "10005070", "卓蘭鎮", 24.326781, 120.837951),
        township("MIAOLI", "10005080", "大湖鄉", 24.398307, 120.876485),
        township("MIAOLI", "10005090", "公館鄉", 24.497940, 120.844611),
        township("MIAOLI", "10005100", "銅鑼鄉", 24.460903, 120.790113),
        township("MIAOLI", "10005110", "南庄鄉", 24.569185, 121.021173),
        township("MIAOLI", "10005120", "頭屋鄉", 24.571422, 120.885106),
        township("MIAOLI", "10005130", "三義鄉", 24.379370, 120.776323),
        township("MIAOLI", "10005140", "西湖鄉", 24.534343, 120.761213),
        township("MIAOLI", "10005150", "造橋鄉", 24.627891, 120.853648),
        township("MIAOLI", "10005160", "三灣鄉", 24.631312, 120.929031),
        township("MIAOLI", "10005170", "獅潭鄉", 24.522905, 120.926920),
        township("MIAOLI", "10005180", "泰安鄉", 24.404664, 121.079590),
    )
    cls.NANTOU = _NANTOU(
        township("NANTOU", "10008010", "南投市", 23.922027, 120.677313),
        township("NANTOU", "10008020", "埔里鎮", 23.974371, 120.983973),
        township("NANTOU", "10008030", "草屯鎮", 23.982483, 120.742555),
        township("NANTOU", "10008040", "竹山鎮", 23.715294, 120.686826),
        township("NANTOU", "10008050", "集集鎮", 23.837623, 120.782709),
        township("NANTOU", "10008060", "名間鄉", 23.845809, 120.674104),
        township("NANTOU", "10008070", "鹿谷鄉", 23.733724, 120.781874),
        township("NANTOU", "10008080", "中寮鄉", 23.908450, 120.781683),
        township("NANTOU", "10008090", "魚池鄉", 23.871561, 120.929789),
        township("NANTOU", "10008100", "國姓鄉", 24.010238, 120.850426),
        township("NANTOU", "10008110", "水里鄉", 23.809146, 120.875262),
        township("NANTOU", "10008120", "信義鄉", 23.650010, 121.017614),
        township("NANTOU", "10008130", "仁愛鄉", 24.027485, 121.131116),
    )
    cls.NEW_TAIPEI = _NEW_TAIPEI(
        township("NEW_TAIPEI", "65000010", "板橋區", 25.005932, 121.453238),
        township("NEW_TAIPEI", "65000020", "三重區", 25.066634, 121.486911),
        township("NEW_TAIPEI", "65000030", "中和區", 24.989523, 121.505077),
        township("NEW_TAIPEI", "65000040", "永和區", 25.007600, 121.516921),
        township("NEW_TAIPEI", "65000050", "新莊區", 25.032022, 121.438991),
        township("NEW_TAIPEI", "65000060", "新店區", 24.928420, 121.538897),
        township("NEW_TAIPEI", "65000070", "樹林區", 24.981425, 121.401834),
        township("NEW_TAIPEI", "65000080", "鶯歌區", 24.955173, 121.347695),
        township("NEW_TAIPEI", "65000090", "三峽區", 24.871097, 121.415416),
        township("NEW_TAIPEI", "65000100", "淡水區", 25.183622, 121.459449),
        township("NEW_TAIPEI", "65000110", "汐止區", 25.083577, 121.650506),
        township("NEW_TAIPEI", "65000120", "瑞芳區", 25.089158, 121.803369),
        township("NEW_TAIPEI", "65000130", "土城區", 24.965952, 121.445935),
        township("NEW_TAIPEI", "65000140", "蘆洲區", 25.087953, 121.469176),
        township("NEW_TAIPEI", "65000150", "五股區", 25.096538, 121.434055),
        township("NEW_TAIPEI", "65000160", "泰山區", 25.052721, 121.417589),
        township("NEW_TAIPEI", "65000170", "林口區", 25.101357, 121.346545),
        township("NEW_TAIPEI", "65000180", "深坑區", 24.997467, 121.622403),
        township("NEW_TAIPEI", "65000190", "石碇區", 24.949697, 121.636079),
        township("NEW_TAIPEI", "65000200", "坪林區", 24.912147, 121.724522),
        township("NEW_TAIPEI", "65000210", "三芝區", 25.230950, 121.525276),
        township("NEW_TAIPEI", "65000220", "石門區", 25.257676, 121.583229),
        township("NEW_TAIPEI", "65000230", "八里區", 25.127716, 121.393641),
        township("NEW_TAIPEI", "65000240", "平溪區", 25.025709, 121.748915),
        township("NEW_TAIPEI", "65000250", "雙溪區", 24.998517, 121.820736),
        township("NEW_TAIPEI", "65000260", "貢寮區", 25.041529, 121.911535),
        township("NEW_TAIPEI", "65000270", "金山區", 25.219356, 121.606916),
        township("NEW_TAIPEI", "65000280", "萬里區", 25.176456, 121.656355),
        township("NEW_TAIPEI", "65000290", "烏來區", 24.783433, 121.520235),
    )
    cls.PENGHU = _PENGHU(
        township("PENGHU", "10016010", "馬公市", 23.550810, 119.614046),
        township("PENGHU", "10016020", "湖西鄉", 23.580471, 119.655113),
        township("PENGHU", "10016030", "白沙鄉", 23.641756, 119.596871),
        township("PENGHU", "10016040", "西嶼鄉", 23.607570, 119.512942),
        township("PENGHU", "10016050", "望安鄉", 23.374918, 119.502797),
        township("PENGHU", "10016060", "七美鄉", 23.203982, 119.431574),
    )
    cls.PINGTUNG = _PINGTUNG(
        township("PINGTUNG", "10013010", "屏東市", 22.666341, 120.473508),
        township("PINGTUNG", "10013020", "潮州鎮", 22.534687, 120.563153),
        township("PINGTUNG", "10013030", "東港鎮", 22.463626, 120.468220),
        township("PINGTUNG", "10013040", "恆春鎮", 21.979183, 120.744029),
        township("PINGTUNG", "10013050", "萬丹鄉", 22.577590, 120.476478),
        township("PINGTUNG", "10013060", "長治鄉", 22.691010, 120.552615),
        township("PINGTUNG", "10013070", "麟洛鄉", 22.645779, 120.527762),
        township("PINGTUNG", "10013080", "九如鄉", 22.730311, 120.480547),
        township("PINGTUNG", "10013090", "里港鄉", 22.796970, 120.504319),
        township("PINGTUNG", "10013100", "鹽埔鄉", 22.739794, 120.564205),
        township("PINGTUNG", "10013110", "高樹鄉", 22.802483, 120.590239),
        township("PINGTUNG", "10013120", "萬巒鄉", 22.587926, 120.597592),
        township("PINGTUNG", "10013130", "內埔鄉", 22.646358, 120.582581),
        township("PINGTUNG", "10013140", "竹田鄉", 22.592269, 120.538051),
        township("PINGTUNG", "10013150", "新埤鄉", 22.485831, 120.580564),
        township("PINGTUNG", "10013160", "枋寮鄉", 22.399155, 120.596402),
        township("PINGTUNG", "10013170", "新園鄉", 22.513379, 120.446323),
        township("PINGTUNG", "10013180", "崁頂鄉", 22.518460, 120.498532),
        township("PINGTUNG", "10013190", "林邊鄉", 22.440188, 120.511495),
        township("PINGTUNG", "10013200", "南州鄉", 22.481103, 120.514874),
        township("PINGTUNG", "10013210", "佳冬鄉", 22.429706, 120.545953),
        township("PINGTUNG", "10013220", "琉球鄉", 22.339193, 120.372495),
        township("PINGTUNG", "10013230", "車城鄉", 22.076155, 120.749405),
        township("PINGTUNG", "10013240", "滿州鄉", 22.057829, 120.840701),
        township("PINGTUNG", "10013250", "枋山鄉", 22.249245, 120.660710),
        township("PINGTUNG", "10013260", "三地門鄉", 22.786598, 120.678323),
        township("PINGTUNG", "10013270", "霧臺鄉", 22.748113, 120.806601),
        township("PINGTUNG", "10013280", "瑪家鄉", 22.669400, 120.689920),
        township("PINGTUNG", "10013290", "泰武鄉", 22.598230, 120.690881),
        township("PINGTUNG", "10013300", "來義鄉", 22.502190, 120.691251),
        township("PINGTUNG", "10013310", "春日鄉", 22.405970, 120.692860),
        township("PINGTUNG", "10013320", "獅子鄉", 22.239357, 120.764958),
        township("PINGTUNG", "10013330", "牡丹鄉", 22.152832, 120.815230),
    )
    cls.TAICHUNG = _TAICHUNG(
        township("TAICHUNG", "66000010", "中區", 24.141842, 120.680583),
        township("TAICHUNG", "66000020", "東區", 24.137208, 120.697941),
        township("TAICHUNG", "66000030", "南區", 24.120161, 120.664696),
        township("TAICHUNG", "66000040", "西區", 24.146225, 120.661877),
        township("TAICHUNG", "66000050", "北區", 24.158273, 120.684091),
        township("TAICHUNG", "66000060", "西屯區", 24.184168, 120.624059),
        township("TAICHUNG", "66000070", "南屯區", 24.139827, 120.619542),
        township("TAICHUNG", "66000080", "北屯區", 24.188031, 120.757323),
        township("TAICHUNG", "66000090", "豐原區", 24.250176, 120.734587),
        township("TAICHUNG", "66000100", "東勢區", 24.242117, 120.851918),
        township("TAICHUNG", "66000110", "大甲區", 24.377675, 120.662411),
        township("TAICHUNG", "66000120", "清水區", 24.296371, 120.578336),
        township("TAICHUNG", "66000130", "沙鹿區", 24.230824, 120.575932),
        township("TAICHUNG", "66000140", "梧棲區", 24.252998, 120.523212),
        township("TAICHUNG", "66000150", "后里區", 24.318257, 120.718583),
        township("TAICHUNG", "66000160", "神岡區", 24.264072, 120.675818),
        township("TAICHUNG", "66000170", "潭子區", 24.211320, 120.712448),
        township("TAICHUNG", "66000180", "大雅區", 24.230364, 120.641646),
        township("TAICHUNG", "66000190", "新社區", 24.177668, 120.817614),
        township("TAICHUNG", "66000200", "石岡區", 24.262707, 120.781903),
        township("TAICHUNG", "66000210", "外埔區", 24.330866, 120.657488),
        township("TAICHUNG", "66000220", "大安區", 24.364904, 120.588840),
        township("TAICHUNG", "66000230", "烏日區", 24.082246, 120.634135),
        township("TAICHUNG", "66000240", "大肚區", 24.142550, 120.553270),
        township("TAICHUNG", "66000250", "龍井區", 24.209110, 120.506662),
        township("TAICHUNG", "66000260", "霧峰區", 24.045450, 120.727429),
        township("TAICHUNG", "66000270", "太平區", 24.104897, 120.770980),
        township("TAICHUNG", "66000280", "大里區", 24.097652, 120.693959),
        township("TAICHUNG", "66000290", "和平區", 24.274413, 121.133469),
    )
    cls.TAINAN = _TAINAN(
        township("TAINAN", "67000010", "新營區", 23.299735, 120.296539),
        township("TAINAN", "67000020", "鹽水區", 23.300894, 120.245908),
        township("TAINAN", "67000030", "白河區", 23.350484, 120.445903),
        township("TAINAN", "67000040", "柳營區", 23.268360, 120.337103),
        township("TAINAN", "67000050", "後壁區", 23.359402, 120.332716),
        township("TAINAN", "67000060", "東山區", 23.280905, 120.458119),
        township("TAINAN", "67000070", "麻豆區", 23.181007, 120.252930),
        township("TAINAN", "67000080", "下營區", 23.233092, 120.253716),
        township("TAINAN", "67000090", "六甲區", 23.228102, 120.385642),
        township("TAINAN", "67000100", "官田區", 23.189833, 120.354953),
        township("TAINAN", "67000110", "大內區", 23.150611, 120.392373),
        township("TAINAN", "67000120", "佳里區", 23.164819, 120.182033),
        township("TAINAN", "67000130", "學甲區", 23.254021, 120.180160),
        township("TAINAN", "67000140", "西港區", 23.120657, 120.197670),
        township("TAINAN", "67000150", "七股區", 23.119398, 120.102700),
        township("TAINAN", "67000160", "將軍區", 23.211381, 120.129010),
        township("TAINAN", "67000170", "北門區", 23.282601, 120.122333),
        township("TAINAN", "67000180", "新化區", 23.036119, 120.331513),
        township("TAINAN", "67000190", "善化區", 23.140699, 120.302660),
        township("TAINAN", "67000200", "新市區", 23.082185, 120.292229),
        township("TAINAN", "67000210", "安定區", 23.100786, 120.224391),
        township("TAINAN", "67000220", "山上區", 23.104601, 120.402317),
        township("TAINAN", "67000230", "玉井區", 23.126372, 120.461132),
        township("TAINAN", "67000240", "楠西區", 23.177316, 120.513513),
        township("TAINAN", "67000250", "南化區", 23.121132, 120.568804),
        township("TAINAN", "67000260", "左鎮區", 23.023092, 120.407005),
        township("TAINAN", "67000270", "仁德區", 22.945227, 120.243185),
        township("TAINAN", "67000280", "歸仁區", 22.955496, 120.294199),
        township("TAINAN", "67000290", "關廟區", 22.950645, 120.334774),
        township("TAINAN", "67000300", "龍崎區", 22.957074, 120.392081),
        township("TAINAN", "67000310", "永康區", 23.029175, 120.253011),
        township("TAINAN", "67000320", "東區", 22.980541, 120.230869),
        township("TAINAN", "67000330", "南區", 22.950251, 120.194196),
        township("TAINAN", "67000340", "北區", 23.010111, 120.203892),
        township("TAINAN", "67000350", "安南區", 23.044137, 120.145139),
        township("TAINAN", "67000360", "安平區", 22.985639, 120.167235),
        township("TAINAN", "67000370", "中西區", 22.994394, 120.199093),
    )
    cls.TAIPEI = _TAIPEI(
        township("TAIPEI", "63000010", "松山區", 25.060493, 121.557457),
        township("TAIPEI", "63000020", "信義區", 25.028769, 121.573011),
        township("TAIPEI", "63000030", "大安區", 25.026763, 121.538949),
        township("TAIPEI", "63000040", "中山區", 25.068767, 121.530096),
        township("TAIPEI", "63000050", "中正區", 25.029388, 121.513292),
        township("TAIPEI", "63000060", "大同區", 25.064505, 121.512882),
        township("TAIPEI", "63000070", "萬華區", 25.029449, 121.495311),
        township("TAIPEI", "63000080", "文山區", 24.988001, 121.573132),
        township("TAIPEI", "63000090", "南港區", 25.038402, 121.606297),
        township("TAIPEI", "63000100", "內湖區", 25.083459, 121.594744),
        township("TAIPEI", "63000110", "士林區", 25.134769, 121.567577),
        township("TAIPEI", "63000120", "北投區", 25.152951, 121.519736),
    )
    cls.TAITUNG = _TAITUNG(
        township("TAITUNG", "10014010", "臺東市", 22.751523, 121.110209),
        township("TAITUNG", "10014020", "成功鎮", 23.105766, 121.351210),
        township("TAITUNG", "10014030", "關山鎮", 23.053855, 121.176517),
        township("TAITUNG", "10014040", "卑南鄉", 22.773702, 120.989943),
        township("TAITUNG", "10014050", "鹿野鄉", 22.948944, 121.164148),
        township("TAITUNG", "10014060", "池上鄉", 23.092754, 121.226264),
        township("TAITUNG", "10014070", "東河鄉", 22.980838, 121.259181),
        township("TAITUNG", "10014080", "長濱鄉", 23.328639, 121.433436),
        township("TAITUNG", "10014090", "太麻里鄉", 22.579650, 120.986939),
        township("TAITUNG", "10014100", "大武鄉", 22.377275, 120.897197),
        township("TAITUNG", "10014110", "綠島鄉", 22.655280, 121.491249),
        township("TAITUNG", "10014120", "海端鄉", 23.123447, 121.031643),
        township("TAITUNG", "10014130", "延平鄉", 22.886724, 120.961777),
        township("TAITUNG", "10014140", "金峰鄉", 22.584552, 120.859582),
        township("TAITUNG", "10014150", "達仁鄉", 22.369149, 120.810077),
        township("TAITUNG", "10014160", "蘭嶼鄉", 22.042274, 121.543052),
    )
    cls.TAOYUAN = _TAOYUAN(
        township("TAOYUAN", "68000010", "桃園區", 24.997177, 121.302039),
        township("TAOYUAN", "68000020", "中壢區", 24.976748, 121.212295),
        township("TAOYUAN", "68000030", "大溪區", 24.870983, 121.300945),
        township("TAOYUAN", "68000040", "楊梅區", 24.915606, 121.124025),
        township("TAOYUAN", "68000050", "蘆竹區", 25.055328, 121.284130),
        township("TAOYUAN", "68000060", "大園區", 25.062065, 121.203671),
        township("TAOYUAN", "68000070", "龜山區", 25.021476, 121.367289),
        township("TAOYUAN", "68000080", "八德區", 24.947971, 121.297649),
        township("TAOYUAN", "68000090", "龍潭區", 24.846752, 121.209493),
        township("TAOYUAN", "68000100", "平鎮區", 24.921895, 121.220064),
        township("TAOYUAN", "68000110", "新屋區", 24.976262, 121.072240),
        township("TAOYUAN", "68000120", "觀音區", 25.023877, 121.096483),
        township("TAOYUAN", "68000130", "復興區", 24.716033, 121.375724),
    )
    cls.YILAN = _YILAN(
        township("YILAN", "10002010", "宜蘭市", 24.748836, 121.758209),
        township("YILAN", "10002020", "羅東鎮", 24.685081, 121.762295),
        township("YILAN", "10002030", "蘇澳鎮", 24.543454, 121.856274),
        township("YILAN", "10002040", "頭城鎮", 24.897867, 121.827724),
        township("YILAN", "10002050", "礁溪鄉", 24.812541, 121.739522),
        township("YILAN", "10002060", "壯圍鄉", 24.759962, 121.803473),
        township("YILAN", "10002070", "員山鄉", 24.738123, 121.665855),
        township("YILAN", "10002080", "冬山鄉", 24.646450, 121.761055),
        township("YILAN", "10002090", "五結鄉", 24.680666, 121.809596),
        township("YILAN", "10002100", "三星鄉", 24.668843, 121.667917),
        township("YILAN", "10002110", "大同鄉", 24.544657, 121.531771),
        township("YILAN", "10002120", "南澳鄉", 24.465539, 121.710677),
    )
    cls.YUNLIN = _YUNLIN(
        township("YUNLIN", "10009010", "斗六市", 23.705280, 120.569782),
        township("YUNLIN", "10009020", "斗南鎮", 23.677248, 120.462322),
        township("YUNLIN", "10009030", "虎尾鎮", 23.707778, 120.429907),
        township("YUNLIN", "10009040", "西螺鎮", 23.779476, 120.450323),
        township("YUNLIN", "10009050", "土庫鎮", 23.696070, 120.354700),
        township("YUNLIN", "10009060", "北港鎮", 23.589144, 120.300544),
        township("YUNLIN", "10009070", "古坑鄉", 23.633157, 120.570654),
        township("YUNLIN", "10009080", "大埤鄉", 23.643487, 120.427747),
        township("YUNLIN", "10009090", "莿桐鄉", 23.765406, 120.525642),
        township("YUNLIN", "10009100", "林內鄉", 23.752349, 120.614472),
        township("YUNLIN", "10009110", "二崙鄉", 23.787193, 120.396873),
        township("YUNLIN", "10009120", "崙背鄉", 23.781595, 120.327130),
        township("YUNLIN", "10009130", "麥寮鄉", 23.799924, 120.233517),
        township("YUNLIN", "10009140", "東勢鄉", 23.698974, 120.250035),
        township("YUNLIN", "10009150", "褒忠鄉", 23.715146, 120.313072),
        township("YUNLIN", "10009160", "臺西鄉", 23.710563, 120.190144),
        township("YUNLIN", "10009170", "元長鄉", 23.643918, 120.310649),
        township("YUNLIN", "10009180", "四湖鄉", 23.644383, 120.202495),
        township("YUNLIN", "10009190", "口湖鄉", 23.573319, 120.170051),
        township("YUNLIN", "10009200", "水林鄉", 23.568976, 120.239622),
    )
    return (
        *cls.CHANGHUA,
        *cls.CHIAYI_CITY,
        *cls.CHIAYI_COUNTY,
        *cls.HSINCHU_CITY,
        *cls.HSINCHU_COUNTY,
        *cls.HUALIEN,
        *cls.KAOHSIUNG,
        *cls.KEELUNG,
        *cls.KINMEN,
        *cls.LIENCHIANG,
        *cls.MIAOLI,
        *cls.NANTOU,
        *cls.NEW_TAIPEI,
        *cls.PENGHU,
        *cls.PINGTUNG,
        *cls.TAICHUNG,
        *cls.TAINAN,
        *cls.TAIPEI,
        *cls.TAITUNG,
        *cls.TAOYUAN,
        *cls.YILAN,
        *cls.YUNLIN,
    )
