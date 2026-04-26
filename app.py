import streamlit as st
import pandas as pd
import os
import logging
import requests
import time
from datetime import datetime, timedelta, date
from streamlit_autorefresh import st_autorefresh
from bs4 import BeautifulSoup

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(DATA_DIR, "update_log.txt")

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8",
)
logger = logging.getLogger(__name__)

SSQ_DRAW_WEEKDAYS = [1, 3, 6]
SSQ_DRAW_TIME = "21:15:00"
DLT_DRAW_WEEKDAYS = [0, 2, 5]
DLT_DRAW_TIME = "21:10:00"

SSQ_API_URL = "https://www.cwl.gov.cn/cwl_admin/front/cwlkj/search/kjxx/findDrawNotice"
DLT_API_URL = "https://webapi.sporttery.cn/gateway/lottery/getHistoryPageListV1.qry"

PAGE_SIZE_OPTIONS = [10, 20, 50, 500]
DEFAULT_PAGE_SIZE = 10

AUTO_REFRESH_TIMES = ["21:15", "21:10", "22:00"]
AUTO_REFRESH_INTERVAL_MS = 60 * 1000

SSQ_FIRST_DATE = date(2003, 2, 16)
DLT_FIRST_DATE = date(2007, 5, 30)

WEEKDAY_SHORT = ["一", "二", "三", "四", "五", "六", "日"]

RESPONSIVE_CSS = """
<style>
/* ========== 全局响应式基础 ========== */
@media (max-width: 768px) {
    .stApp .block-container {
        padding-left: 8px !important;
        padding-right: 8px !important;
        padding-top: 2rem !important;
        max-width: 100% !important;
    }
    .stApp header { display: none !important; }
    section[data-testid="stSidebarContent"] > div:first-child {
        padding-top: 2rem !important;
    }
    [data-testid="stSidebar"] {
        min-width: 200px !important;
        max-width: 260px !important;
    }
    h1 { font-size: 1.3rem !important; }
    h2, h3 { font-size: 1.1rem !important; }
}

/* ========== 开奖数据行 - 响应式卡片 ========== */
.lottery-row {
    display: flex;
    align-items: center;
    padding: 10px 14px;
    border-bottom: 1px solid #eee;
    gap: 12px;
    flex-wrap: nowrap;
    overflow: hidden;
}
.lottery-row .row-period {
    min-width: 58px;
    font-weight: 600;
    color: #333;
    font-size: 14px;
    flex-shrink: 0;
}
.lottery-row .row-date {
    min-width: 100px;
    color: #1E90FF;
    font-weight: bold;
    font-size: 13px;
    flex-shrink: 0;
}
.lottery-row .row-balls {
    display: flex;
    align-items: center;
    gap: 2px;
    flex-wrap: wrap;
    flex: 1;
    min-width: 0;
}
.lottery-row .row-pool {
    color: #e17055;
    font-weight: 600;
    font-size: 13px;
    white-space: nowrap;
    flex-shrink: 0;
    margin-left: auto;
}

/* 球号 - 响应式尺寸 */
.ball-red, .ball-blue {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 50%;
    color: white;
    font-weight: bold;
    margin: 1px 2px;
    width: 30px;
    height: 30px;
    font-size: 13px;
    flex-shrink: 0;
}
.ball-red { background: #FF4757; }
.ball-blue { background: #4FACFE; }

/* 表头行 */
.lottery-header {
    display: flex;
    align-items: center;
    padding: 8px 14px;
    background: #f8f9fa;
    font-weight: bold;
    font-size: 13px;
    gap: 12px;
    border-bottom: 2px solid #ddd;
}
.lottery-header .hdr-period { min-width: 58px; }
.lottery-header .hdr-date { min-width: 100px; }
.lottery-header .hdr-pool { margin-left: auto; white-space: nowrap; }

/* ========== 移动端卡片式布局 ========== */
@media (max-width: 768px) {
    .lottery-row {
        flex-wrap: wrap;
        padding: 10px 10px;
        gap: 6px;
    }
    .lottery-row .row-period {
        min-width: auto;
        font-size: 13px;
    }
    .lottery-row .row-date {
        min-width: auto;
        font-size: 12px;
    }
    .lottery-row .row-balls {
        order: 3;
        width: 100%;
        gap: 2px;
        padding-top: 4px;
    }
    .lottery-row .row-pool {
        order: 2;
        margin-left: auto;
        font-size: 12px;
    }
    .ball-red, .ball-blue {
        width: 28px;
        height: 28px;
        font-size: 12px;
        margin: 1px 1px;
    }
    .lottery-header {
        font-size: 12px;
        padding: 6px 10px;
        gap: 8px;
    }
    .lottery-header .hdr-period { min-width: auto; }
    .lottery-header .hdr-date { min-width: auto; }
}

/* ========== 超小屏幕 (<375px) ========== */
@media (max-width: 374px) {
    .lottery-row {
        padding: 8px 6px;
        gap: 4px;
    }
    .lottery-row .row-period { font-size: 12px; }
    .lottery-row .row-date { font-size: 11px; }
    .lottery-row .row-pool { font-size: 11px; }
    .ball-red, .ball-blue {
        width: 26px;
        height: 26px;
        font-size: 11px;
        margin: 1px;
    }
}

/* ========== 开奖时间卡片 ========== */
.draw-card {
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: white;
    padding: 14px 18px;
    border-radius: 12px;
    margin-bottom: 16px;
}
.draw-card-title {
    font-weight: bold;
    font-size: 16px;
    margin-bottom: 8px;
}
.draw-card-item {
    font-size: 14px;
    margin-bottom: 4px;
}
@media (max-width: 768px) {
    .draw-card {
        padding: 10px 12px;
        border-radius: 8px;
    }
    .draw-card-title { font-size: 14px; margin-bottom: 6px; }
    .draw-card-item { font-size: 12px; margin-bottom: 3px; }
}

/* ========== 热号进度条 ========== */
.hot-row {
    display: flex;
    align-items: center;
    margin-bottom: 8px;
}
.hot-ball {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 40px;
    height: 40px;
    border-radius: 50%;
    color: white;
    font-weight: bold;
    font-size: 16px;
    margin-right: 10px;
    flex-shrink: 0;
}
.hot-ball-red { background: linear-gradient(135deg, #FF6B6B, #FF4757); }
.hot-ball-blue { background: linear-gradient(135deg, #4FACFE, #00F2FE); }
.hot-bar-track {
    flex: 1;
    background: #f0f0f0;
    border-radius: 6px;
    height: 28px;
    position: relative;
    overflow: hidden;
    min-width: 0;
}
.hot-bar-fill-red {
    height: 100%;
    background: linear-gradient(90deg, #FF6B6B, #FF4757);
    border-radius: 6px;
}
.hot-bar-fill-blue {
    height: 100%;
    background: linear-gradient(90deg, #4FACFE, #00F2FE);
    border-radius: 6px;
}
.hot-bar-label {
    position: absolute;
    right: 8px;
    top: 50%;
    transform: translateY(-50%);
    font-size: 13px;
    font-weight: 600;
    color: #333;
}
@media (max-width: 768px) {
    .hot-ball {
        width: 36px;
        height: 36px;
        font-size: 14px;
        margin-right: 8px;
    }
    .hot-bar-track { height: 24px; }
    .hot-bar-label { font-size: 11px; right: 6px; }
}

/* ========== 分页组件 ========== */
@media (max-width: 768px) {
    .pagination-info { font-size: 12px !important; }
    .page-indicator { font-size: 13px !important; }
    button[kind="header"] { min-height: 44px !important; }
    .stButton > button { min-height: 44px !important; min-width: 44px !important; }
    .stSelectbox > div > div { min-height: 44px !important; }
    .stSlider { padding: 0.5rem 0 !important; }
    .stDownloadButton > button { min-height: 44px !important; width: 100% !important; }
}

/* ========== Streamlit列布局移动端堆叠 ========== */
@media (max-width: 768px) {
    div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
        width: 100% !important;
        flex: 1 1 100% !important;
    }
}

/* ========== 日期选择器 ========== */
@media (max-width: 768px) {
    .stDateInput > div > div > input {
        font-size: 14px !important;
        min-height: 44px !important;
    }
}
</style>
"""


def _format_date_with_weekday(date_str):
    try:
        clean = date_str.strip()
        if '(' in clean:
            return clean
        dt = datetime.strptime(clean, '%Y-%m-%d')
        return f"{clean}({WEEKDAY_SHORT[dt.weekday()]})"
    except (ValueError, TypeError):
        return str(date_str)


def _check_auto_refresh_needed():
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    last_refresh_date = st.session_state.get("last_auto_refresh_date", "")

    if last_refresh_date != today_str:
        for t in AUTO_REFRESH_TIMES:
            try:
                h, m = map(int, t.split(":"))
                refresh_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
                if now >= refresh_dt and (now - refresh_dt) < timedelta(minutes=5):
                    st.session_state.last_auto_refresh_date = today_str
                    logger.info(f"定时自动刷新触发: {today_str} {t}")
                    return True
            except Exception:
                pass
    return False


def _get_next_draw_dates(weekdays, draw_time_str, count=3):
    now = datetime.now()
    draw_hms = datetime.strptime(draw_time_str, "%H:%M:%S").time()
    results = []
    search_date = now.date()
    max_search_days = (count // len(weekdays) + 2) * 7
    for _ in range(max_search_days):
        check_dt = datetime.combine(search_date, draw_hms)
        if check_dt > now and search_date.weekday() in weekdays:
            results.append(check_dt)
            if len(results) >= count:
                break
        search_date += timedelta(days=1)
    return results


def _get_csv_path(lottery_type):
    filename = "双色球_history.csv" if lottery_type == "双色球" else "大乐透_history.csv"
    return os.path.join(DATA_DIR, filename)


def _write_update_log(lottery_type, action, record_count=0, new_count=0):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    msg = f"[{timestamp}] {lottery_type} - {action}"
    if record_count > 0:
        msg += f" | 总记录数: {record_count}"
    if new_count > 0:
        msg += f" | 新增记录数: {new_count}"
    logger.info(msg)


def _normalize_ssq_period(code):
    s = str(code).strip()
    if len(s) == 7 and s.isdigit():
        return s[2:]
    return s


def _fetch_ssq_data(page_size=100, page_no=1):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Referer': 'https://www.cwl.gov.cn/ygkj/wqkjgg/ssq/',
    }
    params = {
        'name': 'ssq',
        'issueCount': '',
        'issueStart': '',
        'issueEnd': '',
        'dayStart': '',
        'dayEnd': '',
        'pageNo': page_no,
        'pageSize': page_size,
        'systemType': 'PC',
    }
    try:
        resp = requests.get(SSQ_API_URL, params=params, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        if data.get('state') == 0 and data.get('result'):
            rows = []
            for item in data['result']:
                raw_date = item.get('date', '')
                formatted_date = _format_date_with_weekday(raw_date)
                rows.append({
                    '期号': _normalize_ssq_period(item.get('code', '')),
                    '开奖日期': formatted_date,
                    '红球': item.get('red', ''),
                    '蓝球': item.get('blue', ''),
                    '奖池金额': item.get('poolmoney', ''),
                })
            total = data.get('total', 0)
            return rows, total
    except Exception as e:
        logger.warning(f"双色球数据获取失败(cwl): {e}")
    return [], 0


def _fetch_dlt_data(page_size=100, page_no=1):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Referer': 'https://www.lottery.gov.cn/zst/dlt/',
    }
    params = {
        'gameNo': '85',
        'provinceId': '0',
        'pageSize': page_size,
        'is498': 'true',
        'pageNo': page_no,
    }
    try:
        resp = requests.get(DLT_API_URL, params=params, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        if data.get('value') and data['value'].get('list'):
            rows = []
            for item in data['value']['list']:
                result_str = item.get('lotteryDrawResult', '')
                parts = result_str.split()
                front_zone = ' '.join(parts[:5]) if len(parts) >= 5 else result_str
                back_zone = ' '.join(parts[5:]) if len(parts) > 5 else ''
                raw_date = item.get('lotteryDrawTime', '')
                formatted_date = _format_date_with_weekday(raw_date)
                rows.append({
                    '期号': item.get('lotteryDrawNum', ''),
                    '开奖日期': formatted_date,
                    '前区': front_zone,
                    '后区': back_zone,
                    '奖池金额': item.get('poolBalanceAfterdraw', ''),
                })
            total = data['value'].get('total', 0)
            pages = data['value'].get('pages', 1)
            return rows, total, pages
    except Exception as e:
        logger.warning(f"大乐透数据获取失败: {e}")
    return [], 0, 0


def _fetch_ssq_from_500com():
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://datachart.500.com/ssq/',
    }
    current_year_short = datetime.now().year % 100
    end_period = f"{current_year_short:02d}999"
    url = f"https://datachart.500.com/ssq/history/newinc/history.php?start=03001&end={end_period}"
    try:
        resp = requests.get(url, headers=headers, timeout=60)
        resp.raise_for_status()
        resp.encoding = 'gb2312'
        soup = BeautifulSoup(resp.text, 'html.parser')
        trs = soup.find_all('tr')
        all_rows = []
        for tr in trs:
            tds = tr.find_all('td')
            if len(tds) >= 16:
                period = tds[0].get_text(strip=True)
                if not period or not period[:2].isdigit():
                    continue
                red_balls = ','.join(tds[i].get_text(strip=True) for i in range(1, 7))
                blue_ball = tds[7].get_text(strip=True)
                pool_money = tds[9].get_text(strip=True)
                raw_date = tds[15].get_text(strip=True)
                formatted_date = _format_date_with_weekday(raw_date)
                all_rows.append({
                    '期号': period,
                    '开奖日期': formatted_date,
                    '红球': red_balls,
                    '蓝球': blue_ball,
                    '奖池金额': pool_money,
                })
        logger.info(f"500.com获取双色球数据: {len(all_rows)}条")
        return all_rows, len(all_rows)
    except Exception as e:
        logger.warning(f"500.com双色球数据获取失败: {e}")
        return [], 0


def _fetch_all_ssq_data():
    all_rows, total_available = _fetch_ssq_from_500com()
    if all_rows and len(all_rows) > 100:
        seen = set()
        unique_rows = []
        for row in all_rows:
            if row['期号'] not in seen:
                seen.add(row['期号'])
                unique_rows.append(row)
        return unique_rows, total_available

    logger.info("500.com获取失败或数据不足，尝试cwl.gov.cn...")
    all_rows = []
    page_size = 100
    total_available = 0
    retry_count = 0
    max_retries = 3

    _, total_available = _fetch_ssq_data(page_size=1, page_no=1)
    if total_available == 0:
        return [], 0

    current_year = datetime.now().year
    for year in range(current_year, 2002, -1):
        for half in ['first', 'second']:
            if half == 'first':
                day_start = f"{year}-01-01"
                day_end = f"{year}-06-30"
            else:
                day_start = f"{year}-07-01"
                day_end = f"{year}-12-31"

            page_no = 1
            while True:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'application/json',
                    'Referer': 'https://www.cwl.gov.cn/ygkj/wqkjgg/ssq/',
                }
                params = {
                    'name': 'ssq',
                    'issueCount': '',
                    'issueStart': '',
                    'issueEnd': '',
                    'dayStart': day_start,
                    'dayEnd': day_end,
                    'pageNo': page_no,
                    'pageSize': page_size,
                    'systemType': 'PC',
                }
                try:
                    resp = requests.get(SSQ_API_URL, params=params, headers=headers, timeout=15)
                    resp.raise_for_status()
                    data = resp.json()
                    if data.get('state') == 0 and data.get('result'):
                        for item in data['result']:
                            raw_date = item.get('date', '')
                            formatted_date = _format_date_with_weekday(raw_date)
                            all_rows.append({
                                '期号': _normalize_ssq_period(item.get('code', '')),
                                '开奖日期': formatted_date,
                                '红球': item.get('red', ''),
                                '蓝球': item.get('blue', ''),
                                '奖池金额': item.get('poolmoney', ''),
                            })
                        if len(data['result']) < page_size:
                            break
                        page_no += 1
                        time.sleep(1.0)
                    else:
                        break
                except Exception as e:
                    logger.warning(f"双色球{year}H{half}P{page_no}获取失败: {e}")
                    retry_count += 1
                    if retry_count >= max_retries:
                        break
                    time.sleep(5)
                    continue
                retry_count = 0

            time.sleep(0.5)

        if len(all_rows) >= total_available:
            break

    seen = set()
    unique_rows = []
    for row in all_rows:
        if row['期号'] not in seen:
            seen.add(row['期号'])
            unique_rows.append(row)

    return unique_rows, total_available


def _fetch_all_dlt_data():
    all_rows = []
    page_size = 100
    page_no = 1
    total_available = 0
    retry_count = 0
    max_retries = 3
    while True:
        rows, total, pages = _fetch_dlt_data(page_size=page_size, page_no=page_no)
        if not rows:
            retry_count += 1
            if retry_count >= max_retries:
                logger.error(f"大乐透数据获取失败，已重试{max_retries}次，已获取{len(all_rows)}条")
                break
            time.sleep(5)
            continue
        retry_count = 0
        if page_no == 1:
            total_available = total
        all_rows.extend(rows)
        if page_no >= pages:
            break
        page_no += 1
        time.sleep(1.5)
    return all_rows, total_available


def _get_api_total(lottery_type):
    if lottery_type == "双色球":
        _, total = _fetch_ssq_data(page_size=1, page_no=1)
        if total == 0:
            years = datetime.now().year - 2003 + 1
            total = years * 140
        return total
    else:
        _, total, _ = _fetch_dlt_data(page_size=1, page_no=1)
        return total


def load_lottery_data(lottery_type, progress_bar=None):
    csv_path = _get_csv_path(lottery_type)

    if os.path.exists(csv_path) and os.path.getsize(csv_path) > 100:
        try:
            existing_df = pd.read_csv(csv_path, dtype=str)
            if existing_df.empty or '期号' not in existing_df.columns:
                raise ValueError("数据文件不完整")

            if lottery_type == "双色球":
                existing_df['期号'] = existing_df['期号'].apply(_normalize_ssq_period)
                existing_df = existing_df.drop_duplicates(subset=['期号'], keep='first').reset_index(drop=True)

            if progress_bar:
                progress_bar.progress(20, text="检查数据完整性...")

            api_total = _get_api_total(lottery_type)
            local_count = len(existing_df)

            if local_count < api_total * 0.9:
                if progress_bar:
                    progress_bar.progress(30, text=f"本地{local_count}条，远程{api_total}条，需全量更新...")
                logger.info(f"{lottery_type} 数据不完整: 本地{local_count}条 < 远程{api_total}条，重新全量获取")
                raise ValueError(f"数据不完整: 本地{local_count}条 < 远程{api_total}条")

            if progress_bar:
                progress_bar.progress(40, text="检查远程数据更新...")

            if lottery_type == "双色球":
                new_rows_data = _fetch_ssq_data(page_size=10, page_no=1)[0]
                if not new_rows_data:
                    new_rows_data_500, _ = _fetch_ssq_from_500com()
                    if new_rows_data_500:
                        existing_codes = set(existing_df['期号'].astype(str).tolist())
                        new_rows_data = [r for r in new_rows_data_500 if r['期号'] not in existing_codes]
            else:
                new_rows_data = _fetch_dlt_data(page_size=10, page_no=1)[0]

            if progress_bar:
                progress_bar.progress(70, text="合并数据...")

            if new_rows_data:
                new_df = pd.DataFrame(new_rows_data)
                existing_codes = set(existing_df['期号'].astype(str).tolist())
                new_df = new_df[~new_df['期号'].astype(str).isin(existing_codes)]

                if not new_df.empty:
                    merged = pd.concat([existing_df, new_df], ignore_index=True)
                    merged = merged.drop_duplicates(subset=['期号'], keep='last')
                    merged.to_csv(csv_path, index=False, encoding='utf-8-sig')
                    _write_update_log(lottery_type, "增量追加", len(merged), len(new_df))
                    if progress_bar:
                        progress_bar.progress(100, text="数据更新完成！")
                    return merged, len(new_df)
                else:
                    _write_update_log(lottery_type, "无新增数据", len(existing_df), 0)
                    if progress_bar:
                        progress_bar.progress(100, text="数据已是最新！")
                    return existing_df, 0
            else:
                _write_update_log(lottery_type, "远程数据获取失败，使用本地缓存", len(existing_df), 0)
                if progress_bar:
                    progress_bar.progress(100, text="使用本地缓存数据")
                return existing_df, 0

        except ValueError as ve:
            if "数据不完整" in str(ve):
                pass
            else:
                logger.warning(f"读取本地数据失败: {ve}，将重新获取全量数据")
        except Exception as e:
            logger.warning(f"读取本地数据失败: {e}，将重新获取全量数据")

    if progress_bar:
        progress_bar.progress(10, text="从官方网站获取全量数据...")

    if lottery_type == "双色球":
        all_rows, total_available = _fetch_all_ssq_data()
    else:
        all_rows, total_available = _fetch_all_dlt_data()

    if progress_bar:
        progress_bar.progress(80, text="保存数据到本地...")

    if all_rows:
        df = pd.DataFrame(all_rows)
        df.to_csv(csv_path, index=False, encoding='utf-8-sig')
        if len(all_rows) >= total_available:
            _write_update_log(lottery_type, "全量获取完成", len(df), len(df))
        else:
            _write_update_log(lottery_type, f"部分获取(远程{total_available}条)", len(df), len(df))
        if progress_bar:
            progress_bar.progress(100, text=f"数据获取完成！共{len(df)}条")
        return df, len(df)

    _write_update_log(lottery_type, "数据获取失败", 0, 0)
    if progress_bar:
        progress_bar.progress(100, text="数据获取失败")
    return pd.DataFrame(), 0


def analyze_frequency(df, lottery_type):
    if lottery_type == "双色球":
        red_col = '红球'
        blue_col = '蓝球'
    else:
        red_col = '前区'
        blue_col = '后区'

    red_numbers = []
    for val in df[red_col].dropna():
        s = str(val).replace(',', ' ')
        for num in s.split():
            try:
                red_numbers.append(int(num))
            except ValueError:
                pass

    blue_numbers = []
    for val in df[blue_col].dropna():
        s = str(val).replace(',', ' ')
        for num in s.split():
            try:
                blue_numbers.append(int(num))
            except ValueError:
                pass

    if not red_numbers:
        red_freq = pd.DataFrame(columns=['号码', '出现次数'])
    else:
        red_freq = pd.Series(red_numbers).value_counts().reset_index()
        red_freq.columns = ['号码', '出现次数']
        red_freq = red_freq.sort_values(by='出现次数', ascending=False)

    if not blue_numbers:
        blue_freq = pd.DataFrame(columns=['号码', '出现次数'])
    else:
        blue_freq = pd.Series(blue_numbers).value_counts().reset_index()
        blue_freq.columns = ['号码', '出现次数']
        blue_freq = blue_freq.sort_values(by='出现次数', ascending=False)

    return red_freq, blue_freq


def _format_pool_money(val):
    try:
        num = str(val).replace(',', '').replace(' ', '')
        fval = float(num)
        return f"{fval:,.2f}"
    except (ValueError, TypeError):
        return str(val)


def _extract_date_str(date_val):
    s = str(date_val)
    if '(' in s:
        return s.split('(')[0].strip()
    return s.strip()


def _build_balls_html(numbers, ball_class, separator):
    parts = str(numbers).split(separator) if separator == ',' else str(numbers).split()
    return ''.join(
        f'<span class="{ball_class}">{n.strip()}</span>'
        for n in parts if n.strip()
    )


def _render_lottery_table(df, lottery_type):
    if df.empty:
        st.warning("暂无数据")
        return

    for _, row in df.iterrows():
        period = row.get('期号', '')
        date_str = row.get('开奖日期', '')
        pool = _format_pool_money(row.get('奖池金额', ''))

        if lottery_type == "双色球":
            red_html = _build_balls_html(row.get('红球', ''), 'ball-red', ',')
            blue_html = _build_balls_html(row.get('蓝球', ''), 'ball-blue', ',')
        else:
            red_html = _build_balls_html(row.get('前区', ''), 'ball-red', ' ')
            blue_html = _build_balls_html(row.get('后区', ''), 'ball-blue', ' ')

        st.markdown(
            f'<div class="lottery-row">'
            f'<span class="row-period">{period}</span>'
            f'<span class="row-date">{date_str}</span>'
            f'<span class="row-balls">{red_html}{blue_html}</span>'
            f'<span class="row-pool">💰 {pool}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )


def _render_pagination(total_records, page_size, current_page, key_prefix):
    total_pages = max(1, (total_records + page_size - 1) // page_size)
    current_page = min(current_page, total_pages)

    nav_cols = st.columns([1, 1, 2, 1, 1])

    with nav_cols[0]:
        st.markdown(
            f'<div class="pagination-info" style="display:flex;align-items:center;height:36px;">'
            f'<span style="font-size:13px;color:#666;">共 <b style="color:#333;">{total_records}</b> 条</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with nav_cols[1]:
        selected_size = st.selectbox(
            "每页",
            options=PAGE_SIZE_OPTIONS,
            index=PAGE_SIZE_OPTIONS.index(st.session_state.page_size),
            key=f"{key_prefix}_pagesize",
            label_visibility="collapsed",
        )
        if selected_size != st.session_state.page_size:
            st.session_state.page_size = selected_size
            st.session_state.current_page = 1
            st.rerun()

    with nav_cols[2]:
        btn_cols = st.columns([1, 1, 2, 1, 1])
        with btn_cols[0]:
            if st.button("⏮", key=f"{key_prefix}_first", disabled=(current_page <= 1), use_container_width=True):
                st.session_state.current_page = 1
                st.rerun()
        with btn_cols[1]:
            if st.button("◀", key=f"{key_prefix}_prev", disabled=(current_page <= 1), use_container_width=True):
                st.session_state.current_page = current_page - 1
                st.rerun()
        with btn_cols[2]:
            st.markdown(
                f'<div class="page-indicator" style="text-align:center;font-size:15px;font-weight:600;color:#333;'
                f'padding-top:4px;">第 {current_page} / {total_pages} 页</div>',
                unsafe_allow_html=True,
            )
        with btn_cols[3]:
            if st.button("▶", key=f"{key_prefix}_next", disabled=(current_page >= total_pages), use_container_width=True):
                st.session_state.current_page = current_page + 1
                st.rerun()
        with btn_cols[4]:
            if st.button("⏭", key=f"{key_prefix}_last", disabled=(current_page >= total_pages), use_container_width=True):
                st.session_state.current_page = total_pages
                st.rerun()

    with nav_cols[3]:
        pass

    with nav_cols[4]:
        pass

    return current_page


def _render_hot_numbers_vertical(freq_df, label, top_n=5):
    top = freq_df.head(top_n)
    st.markdown(f"**{label}**")
    if top.empty:
        st.info("暂无数据")
        return
    for _, row in top.iterrows():
        num = int(row['号码'])
        count = int(row['出现次数'])
        bar_width = min(count / top['出现次数'].max() * 100, 100)
        st.markdown(
            f'<div class="hot-row">'
            f'<span class="hot-ball hot-ball-red">{num}</span>'
            f'<div class="hot-bar-track">'
            f'<div class="hot-bar-fill-red" style="width:{bar_width}%;"></div>'
            f'<span class="hot-bar-label">{count}次</span>'
            f'</div></div>',
            unsafe_allow_html=True,
        )


def _render_hot_numbers_vertical_blue(freq_df, label, top_n=3):
    top = freq_df.head(top_n)
    st.markdown(f"**{label}**")
    if top.empty:
        st.info("暂无数据")
        return
    for _, row in top.iterrows():
        num = int(row['号码'])
        count = int(row['出现次数'])
        bar_width = min(count / top['出现次数'].max() * 100, 100)
        st.markdown(
            f'<div class="hot-row">'
            f'<span class="hot-ball hot-ball-blue">{num}</span>'
            f'<div class="hot-bar-track">'
            f'<div class="hot-bar-fill-blue" style="width:{bar_width}%;"></div>'
            f'<span class="hot-bar-label">{count}次</span>'
            f'</div></div>',
            unsafe_allow_html=True,
        )


st.set_page_config(page_title="彩票历史数据分析系统", layout="wide")

st.markdown(RESPONSIVE_CSS, unsafe_allow_html=True)

if 'current_page' not in st.session_state:
    st.session_state.current_page = 1
if 'page_size' not in st.session_state:
    st.session_state.page_size = DEFAULT_PAGE_SIZE
if 'data_cache' not in st.session_state:
    st.session_state.data_cache = {}
if 'last_auto_refresh_date' not in st.session_state:
    st.session_state.last_auto_refresh_date = ""

st_autorefresh(interval=AUTO_REFRESH_INTERVAL_MS, key="auto_refresh_timer")

if _check_auto_refresh_needed():
    for lt in ["双色球", "大乐透"]:
        try:
            if lt in st.session_state.data_cache and not st.session_state.data_cache[lt].empty:
                csv_path = _get_csv_path(lt)
                if lt == "双色球":
                    new_rows_data = _fetch_ssq_data(page_size=10, page_no=1)[0]
                    if not new_rows_data:
                        new_rows_data_500, _ = _fetch_ssq_from_500com()
                        if new_rows_data_500:
                            existing_codes_auto = set(st.session_state.data_cache[lt]['期号'].astype(str).tolist())
                            new_rows_data = [r for r in new_rows_data_500 if r['期号'] not in existing_codes_auto]
                else:
                    new_rows_data = _fetch_dlt_data(page_size=10, page_no=1)[0]
                if new_rows_data:
                    new_df = pd.DataFrame(new_rows_data)
                    existing_df = st.session_state.data_cache[lt]
                    existing_codes = set(existing_df['期号'].astype(str).tolist())
                    new_df = new_df[~new_df['期号'].astype(str).isin(existing_codes)]
                    if not new_df.empty:
                        merged = pd.concat([existing_df, new_df], ignore_index=True)
                        merged = merged.drop_duplicates(subset=['期号'], keep='last')
                        merged = merged.sort_values(by='期号', ascending=False).reset_index(drop=True)
                        merged.to_csv(csv_path, index=False, encoding='utf-8-sig')
                        st.session_state.data_cache[lt] = merged
                        _write_update_log(lt, "定时自动刷新", len(merged), len(new_df))
        except Exception as e:
            logger.error(f"定时自动刷新失败 [{lt}]: {e}")

st.title("🎰 中国彩票历史数据分析系统")
st.markdown("""
**风险提示：** 彩票开奖是独立随机事件，历史频率（冷热号）分析仅供娱乐和编程学习参考，**不能作为预测未来开奖结果的依据**。理性购彩，量力而行！
""")

lottery_choice = st.sidebar.selectbox("选择彩票类型", ["双色球", "大乐透"])

if lottery_choice == "双色球":
    next_draws = _get_next_draw_dates(SSQ_DRAW_WEEKDAYS, SSQ_DRAW_TIME, count=3)
    draw_label = "双色球"
    draw_time_label = "21:15:00"
    first_date = SSQ_FIRST_DATE
else:
    next_draws = _get_next_draw_dates(DLT_DRAW_WEEKDAYS, DLT_DRAW_TIME, count=3)
    draw_label = "大乐透"
    draw_time_label = "21:10:00"
    first_date = DLT_FIRST_DATE

weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
next_draw_lines = []
for i, dt in enumerate(next_draws, 1):
    wd = weekday_names[dt.weekday()]
    next_draw_lines.append(
        f"第{i}次：{dt.strftime('%Y-%m-%d')}（{wd}）{draw_time_label}"
    )

st.markdown(
    f'<div class="draw-card">'
    f'<div class="draw-card-title">🗓️ {draw_label} 未来3次开奖时间</div>'
    + "".join(f'<div class="draw-card-item">📌 {line}</div>' for line in next_draw_lines)
    + f'</div>',
    unsafe_allow_html=True,
)

df = pd.DataFrame()
if lottery_choice in st.session_state.data_cache:
    df = st.session_state.data_cache[lottery_choice]

if df.empty:
    progress = st.progress(0, text="正在从官方网站获取数据...")
    df, new_count = load_lottery_data(lottery_choice, progress_bar=progress)
    if not df.empty:
        df = df.sort_values(by='期号', ascending=False).reset_index(drop=True)
    st.session_state.data_cache[lottery_choice] = df

if df.empty:
    st.error("数据获取失败，请检查网络连接后重试。")
    st.stop()

date_filter_cols = st.columns([1, 1, 2])
with date_filter_cols[0]:
    start_date = st.date_input("开始日期", value=first_date, min_value=first_date, max_value=date.today(), key="start_date_input")
with date_filter_cols[1]:
    end_date = st.date_input("结束日期", value=date.today(), min_value=first_date, max_value=date.today(), key="end_date_input")

if start_date > end_date:
    st.warning("⚠️ 开始日期不能晚于结束日期，已自动调整")
    start_date, end_date = end_date, start_date

df['_sort_date'] = df['开奖日期'].apply(_extract_date_str)
df_filtered = df[
    (df['_sort_date'] >= start_date.strftime('%Y-%m-%d')) &
    (df['_sort_date'] <= end_date.strftime('%Y-%m-%d'))
].copy()
df_filtered = df_filtered.drop(columns=['_sort_date']).reset_index(drop=True)

if df_filtered.empty:
    st.warning(f"所选时间段内无数据，请调整日期范围。数据范围：{first_date} 至今")
    st.stop()

total_records = len(df_filtered)

total_pages = max(1, (total_records + st.session_state.page_size - 1) // st.session_state.page_size)
if st.session_state.current_page > total_pages:
    st.session_state.current_page = total_pages

current_page = st.session_state.current_page
page_size = st.session_state.page_size

start_idx = (current_page - 1) * page_size
end_idx = min(start_idx + page_size, total_records)
page_df = df_filtered.iloc[start_idx:end_idx]

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader(f"📅 {lottery_choice} 往期开奖数据")

    st.markdown(
        '<div class="lottery-header">'
        '<span class="hdr-period">期号</span>'
        '<span class="hdr-date">开奖日期</span>'
        '<span>开奖号码</span>'
        '<span class="hdr-pool">奖池金额（元）</span>'
        '</div>',
        unsafe_allow_html=True,
    )
    _render_lottery_table(page_df, lottery_choice)

    current_page = _render_pagination(total_records, page_size, current_page, key_prefix=lottery_choice)

    csv = df_filtered.to_csv(index=False).encode('utf-8-sig')
    st.download_button(
        label=f"📥 下载 {lottery_choice} 历史数据 (CSV) — 共 {total_records} 条",
        data=csv,
        file_name=f'{lottery_choice}_history.csv',
        mime='text/csv',
    )

with col2:
    st.subheader("🔥 历史热号分析 (出现频率最高)")
    red_freq, blue_freq = analyze_frequency(df_filtered, lottery_choice)

    if lottery_choice == "双色球":
        red_label = "红球"
        blue_label = "蓝球"
    else:
        red_label = "前区"
        blue_label = "后区"

    red_top_n = st.slider(f"{red_label} Top 排名范围", min_value=3, max_value=10, value=5, step=1)
    blue_top_n = st.slider(f"{blue_label} Top 排名范围", min_value=3, max_value=10, value=3, step=1)

    _render_hot_numbers_vertical(red_freq, f"{red_label} 出现次数 Top {red_top_n}", top_n=red_top_n)
    _render_hot_numbers_vertical_blue(blue_freq, f"{blue_label} 出现次数 Top {blue_top_n}", top_n=blue_top_n)

    st.info("💡 根据历史数据分析，最常出现的号码如上图所示。这被称为'热号'，但在数学上，下次摇出它们的概率与未出现的'冷号'完全一样。")
