import pandas as pd
import aiohttp
import asyncio
import os
import sys
import argparse
import json
from tqdm.asyncio import tqdm as tqdm_async

# Windows AsyncIO Policy
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# --- CONFIGURATION ---
BATCH_SIZE = 10
CONCURRENT_REQUESTS = 10

# ---------------------------------------------------------
# STEP 1: V-WORLD PNU EXTRACTION
# ---------------------------------------------------------

async def fetch_pnu_vworld(session, address, api_key):
    if pd.isna(address) or str(address).strip() == "":
        return None
        
    base_url = "https://api.vworld.kr/req/search"
    params = {
        "service": "search", "request": "search", "version": "2.0",
        "size": "1", "page": "1", "query": str(address),
        "type": "address", "category": "parcel", "format": "json",
        "errorformat": "json", "key": api_key
    }
    
    try:
        async with session.get(base_url, params=params, timeout=10) as response:
            if response.status == 200:
                data = await response.json(content_type=None)
                if data.get('response', {}).get('status') == 'OK':
                    items = data['response']['result']['items']
                    if items:
                        return items[0]['id']
    except:
        pass
    return None

async def run_step1(input_file, output_file, vworld_api_key):
    print(f"\n[STEP 1] Extracting PNU from addresses...")
    print(f"Reading: {input_file}")
    
    xls = pd.ExcelFile(input_file)
    output_sheets = {} 
    
    for sheet_name in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet_name)
        
        if '주소' not in df.columns:
            print(f"  - Sheet '{sheet_name}': Skipped (No '주소')")
            output_sheets[sheet_name] = df
            continue
            
        print(f"  - Sheet '{sheet_name}': Processing...")
        
        addresses = df['주소'].tolist()
        pnu_list = []
        
        async with aiohttp.ClientSession() as session:
            sem = asyncio.Semaphore(20) 
            
            async def bounded_fetch(addr):
                async with sem:
                    return await fetch_pnu_vworld(session, addr, vworld_api_key)

            tasks = [bounded_fetch(a) for a in addresses]
            pnu_list = await tqdm_async.gather(*tasks, desc=f"    Fetching PNU")
        
        if 'PNU' in df.columns:
            df.drop(columns=['PNU'], inplace=True)
            
        df.insert(2, 'PNU', pnu_list) 
        output_sheets[sheet_name] = df

    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        for name, df in output_sheets.items():
            df.to_excel(writer, sheet_name=name, index=False)
            
    print(f"Step 1 Complete. Saved to: {output_file}")


# ---------------------------------------------------------
# STEP 2: FARMMAP DATA & MULTI-HEADER
# ---------------------------------------------------------

def safe_pnu_str(val):
    if pd.isna(val): return None
    val_str = str(val).strip()
    if val_str == "": return None
    if "." in val_str: return val_str.split(".")[0]
    return val_str

async def fetch_farmmap_data(session, pnu_list, farmmap_api_key, domain):
    if not pnu_list: return []
    base_url = "https://agis.epis.or.kr/ASD/farmmapApi/getFarmmapDataSeachAnalysisBasePnu.do"
    
    # 도메인이 없으면 기본값 사용 (하지만 팜맵은 도메인 검증이 엄격함)
    if not domain: domain = "http://127.0.0.1"

    params = {
        "pnus": ",".join(pnu_list),
        "columnType": "KOR",
        "apiKey": farmmap_api_key,
        "domain": domain
    }
    headers = {
        "Referer": domain, # Referer 헤더에도 도메인 필수
        "User-Agent": "Mozilla/5.0"
    }
    try:
        async with session.get(base_url, params=params, headers=headers, timeout=60) as response:
            if response.status == 200:
                try:
                    data = await response.json(content_type=None)
                    if data.get("status", {}).get("result") == "S":
                        return data.get("output", {}).get("analysisData", {}).get("data", [])
                except: pass
    except: pass
    return []

def apply_multi_header(df):
    mapping_rules = [
        ('지적 정보', '지목', '지목'),
        ('지적 정보', '지적면적', '지적면적'),
        ('농경지전체', '농경지수', '농경지수'),
        ('농경지전체', '경작면적', '경작면적'),
        ('농경지전체', '경작비율', '경작비율'),
        ('논', '수', '논수'),
        ('논', '면적', '논면적'),
        ('논', '비율', '논비율'),
        ('밭', '수', '밭수'),
        ('밭', '면적', '밭면적'),
        ('밭', '비율', '밭비율'),
        ('과수', '수', '과수수'),
        ('과수', '면적', '과수면적'),
        ('과수', '비율', '과수비율'),
        ('시설', '수', '시설수'),
        ('시설', '면적', '시설면적'),
        ('시설', '비율', '시설비율'),
        ('인삼', '수', '인삼수'),
        ('인삼', '면적', '인삼면적'),
        ('인삼', '비율', '인삼비율'),
        ('비경지', '수', '비경지수'),
        ('비경지', '면적', '비경지면적'),
        ('비경지', '비율', '비경지비율'),
    ]
    
    base_columns = [c for c in df.columns if c not in [rule[2] for rule in mapping_rules]]
    new_columns = []
    
    for col in base_columns:
        new_columns.append(('기본정보', col))
        
    farmmap_col_names = []
    for top, sub, origin in mapping_rules:
        if origin in df.columns:
            new_columns.append((top, sub))
            farmmap_col_names.append(origin)
    
    final_col_order = base_columns + farmmap_col_names
    df_sorted = df[final_col_order].copy()
    df_sorted.columns = pd.MultiIndex.from_tuples(new_columns)
    
    return df_sorted

async def run_step2(input_file, output_file, farmmap_api_key, domain):
    print(f"\n[STEP 2] Fetching FarmMap Data & Formatting...")
    print(f"Reading: {input_file}")
    
    xls = pd.ExcelFile(input_file)
    output_sheets = {} 
    
    for sheet_name in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet_name, dtype={'PNU': str})
        
        if 'PNU' not in df.columns:
            print(f"  - Sheet '{sheet_name}': Skipped (No PNU)")
            output_sheets[sheet_name] = df
            continue
            
        print(f"  - Sheet '{sheet_name}': Processing...")
        
        df['PNU'] = df['PNU'].apply(safe_pnu_str)
        target_pnus = df['PNU'].dropna().tolist()
        
        batches = [target_pnus[i:i+BATCH_SIZE] for i in range(0, len(target_pnus), BATCH_SIZE)]
        results = []
        
        async with aiohttp.ClientSession() as session:
            sem = asyncio.Semaphore(CONCURRENT_REQUESTS)
            async def bounded_fetch(b):
                async with sem:
                    return await fetch_farmmap_data(session, b, farmmap_api_key, domain)
            tasks = [bounded_fetch(b) for b in batches]
            batch_results = await tqdm_async.gather(*tasks, desc=f"    Fetching")
            for br in batch_results: results.extend(br)
            
        if results:
            api_df = pd.DataFrame(results)
            if '필지고유번호' in api_df.columns:
                api_df.drop_duplicates(subset=['필지고유번호'], keep='first', inplace=True)

            if '필지고유번호' in api_df.columns:
                api_df['필지고유번호'] = api_df['필지고유번호'].astype(str)
                df['PNU'] = df['PNU'].astype(str)
                merged = pd.merge(df, api_df, left_on='PNU', right_on='필지고유번호', how='left')
                if '필지고유번호' in merged.columns:
                    merged.drop(columns=['필지고유번호'], inplace=True)
                final_df = apply_multi_header(merged)
                output_sheets[sheet_name] = final_df
            else:
                output_sheets[sheet_name] = df
        else:
            print("    Warning: No data found.")
            output_sheets[sheet_name] = df

    print(f"Saving to: {output_file}")
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        for name, df in output_sheets.items():
            df.to_excel(writer, sheet_name=name)

def load_keys_from_file():
    config_file = "api_keys.json"
    if os.path.exists(config_file):
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {}

def save_keys_to_file(keys):
    """키 정보를 api_keys.json에 저장합니다."""
    config_file = "api_keys.json"
    try:
        # 기존 파일이 있다면 읽어서 병합 (기존 내용 보존)
        current_keys = load_keys_from_file()
        current_keys.update(keys)
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(current_keys, f, indent=4)
        print(f"API Keys saved to {config_file}")
    except Exception as e:
        print(f"Warning: Failed to save API keys. {e}")

async def main():
    parser = argparse.ArgumentParser(description="Farmland Checker Tool (v3)")
    parser.add_argument("input_file", help="Relative path to the input excel file")
    parser.add_argument("--skip-step1", action="store_true", help="Skip PNU extraction step")
    parser.add_argument("--vworld-key", required=False, help="V-World API Key")
    parser.add_argument("--farmmap-key", required=False, help="FarmMap API Key")
    parser.add_argument("--domain", required=False, help="FarmMap API Registered Domain")
    
    args = parser.parse_args()
    
    # 1. 파일에서 키 로드
    file_keys = load_keys_from_file()
    
    # 2. 키 우선순위 결정: CLI 인자 > JSON 파일
    v_key = args.vworld_key if args.vworld_key else file_keys.get("vworld")
    f_key = args.farmmap_key if args.farmmap_key else file_keys.get("farmmap")
    domain = args.domain if args.domain else file_keys.get("domain")
    
    if not domain:
        domain = "http://127.0.0.1" # Default fallback
    
    # 3. 키 검증
    if not v_key and not args.skip_step1:
        print("Error: V-World API Key Required.")
        return
        
    if not f_key:
        print("Error: FarmMap API Key Required.")
        return

    # 4. 키 자동 저장 (CLI로 새로운 키가 들어왔다면)
    new_keys_to_save = {}
    if args.vworld_key and args.vworld_key != file_keys.get("vworld"):
        new_keys_to_save["vworld"] = args.vworld_key
    if args.farmmap_key and args.farmmap_key != file_keys.get("farmmap"):
        new_keys_to_save["farmmap"] = args.farmmap_key
    if args.domain and args.domain != file_keys.get("domain"):
        new_keys_to_save["domain"] = args.domain

    if new_keys_to_save:
        save_keys_to_file(new_keys_to_save)

    # ... 기존 파일 경로 로직 ...
    base_dir = os.getcwd()
    input_path = os.path.join(base_dir, args.input_file)
    
    if not os.path.exists(input_path):
        print(f"Error: File not found: {input_path}")
        return

    filename_no_ext = os.path.splitext(args.input_file)[0]
    file_step1 = filename_no_ext + "_1step.xlsx"
    file_step2 = filename_no_ext + "_2step.xlsx"
    
    abs_step1 = os.path.join(base_dir, file_step1)
    abs_step2 = os.path.join(base_dir, file_step2)

    if not args.skip_step1:
        await run_step1(input_path, abs_step1, v_key)
    else:
        print("[STEP 1] Skipped.")
        if not os.path.exists(abs_step1):
            abs_step1 = input_path

    await run_step2(abs_step1, abs_step2, f_key, domain)
    print("\nAll Steps Completed!")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Error: {e}")
