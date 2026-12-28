import csv
import hashlib
import io
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import List, Optional, Tuple

from dateutil import parser as date_parser


class BillParseError(Exception):
    """账单解析失败"""


@dataclass
class ParsedBill:
    source: str
    occurred_at: datetime
    direction: str  # expense / income
    amount: Decimal
    merchant: str
    product: str
    status: str
    external_id: str
    category_hint: str = ""


@dataclass
class ParseResult:
    source: str
    rows: List[ParsedBill] = field(default_factory=list)
    skipped: int = 0


# 支付宝交易分类 -> 账本分类
ALIPAY_CATEGORY_MAP = {
    "餐饮美食": "吃饭",
    "交通出行": "出行",
    "日用百货": "购物",
    "服饰装扮": "购物",
    "数码电器": "购物",
    "住房物业": "住房",
    "医疗健康": "医疗",
    "文化休闲": "娱乐",
    "充值缴费": "通讯",
    "教育培训": "教育",
    "转账红包": "人情",
    "投资理财": "理财",
    "收入": "收入",
}

# 关键词兜底分类（按顺序匹配，越具体的放越前面）
EXPENSE_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    (
        "吃饭",
        (
            "餐饮", "美食", "外卖", "餐厅", "饭店", "食堂", "小吃", "烧烤", "火锅",
            "咖啡", "奶茶", "茶饮", "星巴克", "麦当劳", "肯德基", "必胜客", "海底捞",
            "饿了么", "美团", "零食", "水果", "生鲜", "买菜", "菜市场", "早餐", "午餐", "晚餐",
        ),
    ),
    (
        "出行",
        (
            "交通", "地铁", "公交", "打车", "出租", "滴滴", "高德", "曹操", "首汽", "t3出行",
            "高铁", "火车", "12306", "机票", "航空", "机场", "加油", "石化", "石油",
            "停车", "共享单车", "哈啰", "青桔", "单车", "洗车", "高速", "etc", "过路",
        ),
    ),
    (
        "住房",
        (
            "房租", "租房", "物业", "水费", "电费", "燃气", "取暖", "宽带", "住房",
            "公寓", "家政", "维修", "装修", "家具",
        ),
    ),
    (
        "通讯",
        ("话费", "流量", "通讯", "中国移动", "中国联通", "中国电信", "移动充值", "联通充值", "电信充值"),
    ),
    (
        "医疗",
        ("医院", "医疗", "诊所", "体检", "挂号", "口腔", "牙科", "药店", "药房", "买药"),
    ),
    (
        "教育",
        ("教育", "培训", "图书", "书店", "学费", "课程", "考试", "学习", "网课"),
    ),
    (
        "娱乐",
        (
            "电影", "影院", "娱乐", "游戏", "steam", "腾讯视频", "爱奇艺", "优酷",
            "哔哩", "b站", "音乐", "网易云", "演出", "旅游", "景区", "门票", "酒店",
            "民宿", "ktv", "健身", "运动",
        ),
    ),
    (
        "人情",
        ("红包", "转账", "礼物", "人情", "孝敬", "捐赠", "礼金"),
    ),
    (
        "购物",
        (
            "购物", "淘宝", "天猫", "京东", "拼多多", "唯品会", "超市", "百货", "商城",
            "服饰", "衣服", "鞋", "箱包", "数码", "电器", "家电", "日用品", "便利店",
            "名创优品", "宜家", "网购",
        ),
    ),
]

SKIP_STATUS_KEYWORDS = ("关闭", "失败", "撤销", "取消", "未支付", "待支付")

TIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y/%m/%d %H:%M:%S",
    "%Y/%m/%d %H:%M",
    "%Y-%m-%d",
    "%Y/%m/%d",
)


def _decode(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise BillParseError("无法识别文件编码，请上传支付宝或微信导出的 CSV 账单")


def _read_rows(text: str) -> List[List[str]]:
    reader = csv.reader(io.StringIO(text))
    return [row for row in reader if any(cell.strip() for cell in row)]


def _find_header(rows: List[List[str]]) -> Tuple[int, List[str]]:
    for index, row in enumerate(rows[:60]):
        cells = [cell.strip().lstrip("\ufeff") for cell in row]
        has_time = any("交易时间" in cell for cell in cells)
        has_direction = any(cell in ("收/支", "收支") for cell in cells)
        if has_time and has_direction:
            return index, cells
    raise BillParseError("未找到账单表头，请确认上传的是支付宝或微信导出的 CSV 账单")


def _find_col(header: List[str], *names: str) -> Optional[int]:
    for name in names:
        if name in header:
            return header.index(name)
    for index, cell in enumerate(header):
        for name in names:
            if name and name in cell:
                return index
    return None


def _cell(row: List[str], index: Optional[int]) -> str:
    if index is None or index >= len(row):
        return ""
    return row[index].strip().strip('"')


def _detect_source(text: str, header: List[str]) -> str:
    if "微信支付" in text:
        return "wechat"
    if "支付宝" in text:
        return "alipay"
    if any("交易分类" in cell or "商品说明" in cell for cell in header):
        return "alipay"
    if any("交易类型" in cell or "商品" in cell for cell in header):
        return "wechat"
    return "alipay"


def _parse_amount(raw: str) -> Optional[Decimal]:
    cleaned = raw.replace("¥", "").replace("￥", "").replace(",", "").replace(" ", "")
    if not cleaned:
        return None
    try:
        amount = Decimal(cleaned).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None
    if amount <= 0:
        return None
    return amount


def _parse_time(raw: str) -> Optional[datetime]:
    value = raw.strip().strip('"')
    if not value:
        return None
    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    try:
        return date_parser.parse(value, fuzzy=True)
    except (ValueError, OverflowError):
        return None


def _build_external_id(trade_no: str, source: str, occurred_at: datetime, direction: str,
                       amount: Decimal, merchant: str, product: str) -> str:
    if trade_no:
        return trade_no[:128]
    digest = hashlib.md5(
        f"{source}|{occurred_at.isoformat()}|{direction}|{amount}|{merchant}|{product}".encode("utf-8")
    ).hexdigest()
    return digest


def classify_category(direction: str, hint: str, merchant: str, product: str, remark: str = "") -> str:
    text = " ".join([hint, merchant, product, remark]).lower()

    if direction == "income":
        if "红包" in text:
            return "红包"
        if any(keyword in text for keyword in ("工资", "薪资", "薪酬", "奖金", "绩效", "补贴")):
            return "工资"
        if any(keyword in text for keyword in ("理财", "基金", "利息", "收益", "余额宝", "分红", "股票")):
            return "理财"
        return "其他收入"

    mapped = ALIPAY_CATEGORY_MAP.get(hint.strip())
    if mapped and mapped != "收入":
        return mapped

    for category_name, keywords in EXPENSE_RULES:
        if any(keyword in text for keyword in keywords):
            return category_name
    return "其他"


def parse_bill(content: bytes, filename: str = "") -> ParseResult:
    """解析支付宝 / 微信导出的 CSV 账单。自动识别来源与编码。"""
    if not content:
        raise BillParseError("文件内容为空")

    text = _decode(content)
    rows = _read_rows(text)
    if not rows:
        raise BillParseError("账单文件没有数据")

    header_index, header = _find_header(rows)
    source = _detect_source(text, header)

    col_time = _find_col(header, "交易时间")
    col_direction = _find_col(header, "收/支", "收支")
    col_amount = _find_col(header, "金额")
    col_merchant = _find_col(header, "交易对方")
    col_product = _find_col(header, "商品说明", "商品")
    col_category = _find_col(header, "交易分类", "交易类型")
    col_status = _find_col(header, "交易状态", "当前状态")
    col_trade_no = _find_col(header, "交易订单号", "交易单号", "交易号")
    col_remark = _find_col(header, "备注")

    if col_time is None or col_direction is None or col_amount is None:
        raise BillParseError("账单缺少必要字段（交易时间 / 收/支 / 金额）")

    result = ParseResult(source=source)

    for row in rows[header_index + 1:]:
        direction_raw = _cell(row, col_direction)
        if direction_raw == "支出":
            direction = "expense"
        elif direction_raw == "收入":
            direction = "income"
        else:
            result.skipped += 1
            continue

        status = _cell(row, col_status)
        if any(keyword in status for keyword in SKIP_STATUS_KEYWORDS):
            result.skipped += 1
            continue

        occurred_at = _parse_time(_cell(row, col_time))
        amount = _parse_amount(_cell(row, col_amount))
        if occurred_at is None or amount is None:
            result.skipped += 1
            continue

        merchant = _cell(row, col_merchant)[:128]
        product = _cell(row, col_product)[:255]
        hint = _cell(row, col_category)
        trade_no = _cell(row, col_trade_no)
        remark = _cell(row, col_remark)

        result.rows.append(
            ParsedBill(
                source=source,
                occurred_at=occurred_at,
                direction=direction,
                amount=amount,
                merchant=merchant,
                product=product,
                status=status,
                external_id=_build_external_id(
                    trade_no, source, occurred_at, direction, amount, merchant, product
                ),
                category_hint=hint,
            )
        )

    if not result.rows:
        raise BillParseError("账单中没有可导入的有效收支记录（仅支持状态正常的支出/收入）")

    return result
