import sys
import os
import asyncio
import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox
import warnings
import json

from farmland_checker_v3 import run_step1, run_step2

warnings.filterwarnings("ignore")

CONFIG_FILE = "api_keys.json"

def get_api_keys():
    """API 키 및 도메인을 로드하거나 사용자에게 입력받아 저장합니다."""
    keys = {}
    
    # 1. 파일에서 로드 시도
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                keys = json.load(f)
        except:
            pass
    
    # 2. 키가 없으면 사용자에게 물어봄 (순차적)
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    save_needed = False

    if not keys.get("vworld"):
        key = simpledialog.askstring("API 설정 (1/3)", "V-World 인증키를 입력하세요:\n(발급: api.vworld.kr)", parent=root)
        if not key: return None 
        keys["vworld"] = key.strip()
        save_needed = True
        
    if not keys.get("farmmap"):
        key = simpledialog.askstring("API 설정 (2/3)", "팜맵(FarmMap) 인증키를 입력하세요:\n(발급: data.go.kr)", parent=root)
        if not key: return None 
        keys["farmmap"] = key.strip()
        save_needed = True

    if not keys.get("domain"):
        # 도메인 입력 (기본값 제공 가능하지만 여기선 입력 유도)
        domain = simpledialog.askstring("API 설정 (3/3)", "팜맵 등록 도메인을 입력하세요:\n(예: http://localhost)", parent=root, initialvalue="http://127.0.0.1")
        if not domain: return None
        keys["domain"] = domain.strip()
        save_needed = True
            
    root.destroy()
    
    # 3. 파일에 저장 (변경사항 있을 시)
    if save_needed:
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(keys, f, indent=4)
        except: pass
        
    return keys

def select_file():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True) 
    
    file_path = filedialog.askopenfilename(
        title="검증할 엑셀 파일을 선택하세요",
        filetypes=[("Excel Files", "*.xlsx;*.xls")]
    )
    root.destroy()
    return file_path

async def process_workflow(input_file, api_keys):
    base_dir = os.path.dirname(input_file)
    filename = os.path.basename(input_file)
    filename_no_ext = os.path.splitext(filename)[0]
    
    file_step1 = os.path.join(base_dir, filename_no_ext + "_1step.xlsx")
    file_step2 = os.path.join(base_dir, filename_no_ext + "_2step.xlsx")

    try:
        # Step 1
        print("\n>>> 1단계: 주소 -> PNU 변환 시작")
        await run_step1(input_file, file_step1, api_keys["vworld"])
        
        # Step 2 (도메인 인자 추가됨)
        print("\n>>> 2단계: 팜맵 농경지 정보 조회 시작")
        target_input = file_step1 if os.path.exists(file_step1) else input_file
        
        # 도메인 fallback
        domain = api_keys.get("domain", "http://127.0.0.1")
        await run_step2(target_input, file_step2, api_keys["farmmap"], domain)
        
        print("\n" + "="*50)
        print(" [완료] 작업 성공!")
        print(f" 결과 파일: {file_step2}")
        print("="*50)
        return True

    except Exception as e:
        print(f"\n[오류 발생] 작업을 완료하지 못했습니다.\n에러 내용: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    print("==================================================")
    print("      농지 방제 필지 자동 검증기 (배포판 v3)")
    print("==================================================")
    
    # 1. API 키 확인 (최초 1회)
    api_keys = get_api_keys()
    if not api_keys:
        print("API 설정을 완료하지 못해 종료합니다.")
        await asyncio.sleep(2)
        return

    print("API 키 및 도메인 설정이 완료되었습니다.")
    
    # 2. 무한 루프
    while True:
        print("\n[대기] 검증할 엑셀 파일을 선택해주세요...")
        input_file = select_file()
        
        if not input_file:
            print("\n파일 선택이 취소되었습니다.")
            # 종료 확인 (재시도 기회 제공)
            choice = input("종료하시겠습니까? (y/n): ").strip().lower()
            if choice == 'y' or choice == '':
                break
            else:
                continue

        print(f"선택된 파일: {input_file}")
        
        await process_workflow(input_file, api_keys)
        
        print("\n------------------------------------------------")
        choice = input("다른 파일을 계속 변환하시겠습니까? (y/n, 엔터=y): ").strip().lower()
        if choice == 'n':
            print("프로그램을 종료합니다.")
            break
        print("다음 작업을 준비합니다...")

    await asyncio.sleep(1)

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"Critical Error: {e}")
        input("Press Enter to exit...")
