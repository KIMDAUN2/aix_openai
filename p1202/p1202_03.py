# 2. 육아기록지, 병상기록지, 부동산계약서 - 이미지 속 글자 부분을 출력
# 글자 부분을 출력
import os
import time
import base64
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from openai import OpenAI


# 1. 파일 불러오기
LAB_DIR = Path(__file__).resolve().parent
load_dotenv()
api_key = os.getenv('open_ai_key')
# 2. client 생성
client = OpenAI(api_key=api_key)

#---------------------------------------------------------------------
# 모델 전달 설정
model = 'gpt-5.6'
allowed_efforts = {'low', 'medium', 'high'}             # 추론 수준
allowed_details = {'auto', 'low', 'high', 'original'}   # 이미지 세부 수준
max_image_bytes = 10 * 1024 * 1024                      # 업로드 이미지 크기 10MB

# 시스템 지시문 - 문서 글자 추출(OCR) 역할
system_instructions = (
    "당신은 문서 이미지에서 글자를 정확하게 옮겨 적는 도우미입니다. "
    "이미지에 실제로 적힌 글자만 그대로 출력하고, 내용을 요약하거나 고치거나 추측해서 채우지 않습니다. "
    "맞춤법이 틀린 글자도 보이는 그대로 적습니다. "
    "문서 내용에 대한 의학적·법률적 판단이나 조언은 하지 않습니다."
)

# 출력 형식
analysis_prompt = '''
이미지 속 글자를 다음 형식으로 출력해 주세요.
[ 문서 종류 ]
- 육아기록지, 병상기록지, 부동산계약서 등 어떤 문서인지 작성합니다.
[ 글자 내용 ]
- 위에서 아래, 왼쪽에서 오른쪽 순서로 보이는 글자를 그대로 옮겨 적습니다.
- 줄바꿈은 원본과 최대한 비슷하게 유지합니다.
- 표가 있으면 '항목 : 내용' 형태로 정리합니다.
- 손글씨, 체크표시(✔), 도장, 서명이 있으면 [손글씨], [체크], [도장], [서명]처럼 표시합니다.
[ 확인 어려운 부분 ]
- 흐리거나 가려져 읽을 수 없는 글자는 본문에 '(확인 어려움)'으로 표시하고, 여기에 위치를 적습니다.
'''.strip()


#---------------------------------------------------------------------------
# 사용자 입력 체크
def validate_options(effort: str, detail: str) -> tuple[str, str]:
    normalized_effort = effort.strip().lower()     # 공백제거, 소문자
    normalized_detail = detail.strip().lower()

    if normalized_effort not in allowed_efforts:
        raise ValueError("추론수준은 'low','medium','high' 중에 선택해 주세요.")
    if normalized_detail not in allowed_details:
        raise ValueError("세부수준은 'auto','low','high','original' 중에 선택해 주세요.")

    return normalized_effort, normalized_detail


#-------------------------------------------------------------------------------
# api 응답 추론 토큰 사용량 체크
def extract_reasoning_token(response: object) -> int:
    usage = getattr(response, 'usage', None)                         # 전체 사용량
    output_details = getattr(usage, 'output_tokens_details', None)   # 출력토큰 정보
    return getattr(output_details, 'reasoning_tokens', 0) or 0       # 추론 토큰 수


#--------------------------------------------------------------------------------
# open ai 이미지 분석 전달
def analyze_image(image_source: str, effort: str, detail: str) -> tuple[str, float, int]:
    effort, detail = validate_options(effort, detail)
    started_at = time.perf_counter()                 # 시작시간

    response = client.responses.create(
        model=model,
        reasoning={'effort': effort},
        instructions=system_instructions,
        input=[
            {
                'role': 'user',
                'content': [
                    {'type': 'input_text', 'text': analysis_prompt},
                    {
                        'type': 'input_image',
                        'image_url': image_source,
                        'detail': detail,
                    },
                ],
            },
        ],
        store=False,   # 서버측 대화상태로 보관하지 않음
    )

    elapsed = time.perf_counter() - started_at       # 경과시간

    # 정상종료가 되지 않았으면 에러처리
    if response.status != 'completed':
        details = getattr(response, 'incomplete_details', None)
        reason = getattr(details, 'reason', '모름')
        raise RuntimeError(f'응답이 완료되지 않았습니다.: {reason}')

    result_text = response.output_text.strip()
    reasoning_tokens = extract_reasoning_token(response)
    return result_text, elapsed, reasoning_tokens    # 추출결과, 경과시간, 토큰수


#----------------------------------------------------------------------------------
# 입력된 url 체크
def validate_web_url(image_url: str) -> str:
    cleaned_url = image_url.strip()
    if any(character.isspace() for character in cleaned_url):
        raise ValueError('URL에는 공백을 포함할 수 없습니다.')

    parsed = urlparse(cleaned_url)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 URL주소를 입력하세요.')

    return cleaned_url


#----------------------------------------------------------------------------------
# 로컬 이미지 경로 체크
def resolve_local_path(raw_path: str) -> Path:
    cleaned_path = raw_path.strip().strip('"').strip("'")   # 끌어다 놓을 때 붙는 따옴표 제거

    candidate = Path(cleaned_path).expanduser()
    if not candidate.is_absolute():              # 상대경로면 현재 파일 폴더 기준
        candidate = LAB_DIR / candidate
    candidate = candidate.resolve()

    if not candidate.is_file():
        raise ValueError(f'파일을 찾을 수 없습니다: {candidate}')
    return candidate


#-----------------------------------------------------------------------------------
# 이미지 파일 형식 체크 (파일 내용의 시작 바이트로 확인)
def detect_image_mime(image_bytes: bytes) -> str:
    if image_bytes.startswith(b"\xff\xd8\xff"):              # jpg
        return 'image/jpeg'
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):         # png
        return 'image/png'
    if (
        len(image_bytes) >= 12
        and image_bytes.startswith(b"RIFF")
        and image_bytes[8:12] == b"WEBP"
    ):
        return 'image/webp'

    raise ValueError('실제 형식이 jpg,png,webp가 아닙니다. 제대로 된 이미지를 등록해 주세요.')


#------------------------------------------------------------------------------------
# Base64 변환 - open ai로 전달할 data url 생성
def to_data_url(image_path: Path) -> str:
    image_size = image_path.stat().st_size
    if image_size == 0:
        raise ValueError('빈 이미지 입니다.')
    if image_size > max_image_bytes:
        raise ValueError('최대 이미지 크기는 10MB입니다.')

    image_bytes = image_path.read_bytes()
    mime_type = detect_image_mime(image_bytes)
    encoded = base64.b64encode(image_bytes).decode('ascii')

    # 형식: data:image/png;base64,iVBORw0KGgo....
    return f'data:{mime_type};base64,{encoded}'


#------------------------------------------------------------------------------------
# 프로그램 시작
def main() -> None:
    try:
        mode = input('입력방식을 선택하세요.(url/file): ').strip().lower()
        effort = input(
            '추론수준을 선택하세요.(low/medium/high, 기본 medium): ').strip().lower()
        detail = input(
            '세부수준을 선택하세요.(auto/low/high/original, 기본 high): ').strip().lower()
        effort = effort or 'medium'
        detail = detail or 'high'

        # 이미지 링크 입력 / url 또는 file
        if mode == 'url':
            # http,https인지 확인, 도메인 포함되어 있는지 확인
            image_source = validate_web_url(input('이미지 url 입력: '))
        elif mode == 'file':
            # 상대경로이면 절대경로로 변경, jpg,png,webp인지 체크
            image_path = resolve_local_path(input('로컬 이미지 경로 입력: '))
            # base64 변경
            image_source = to_data_url(image_path)
        else:
            raise ValueError('입력방식은 url 또는 file 만 가능합니다.')

        # 모델 전달 - open ai 데이터 전달 / 추출결과, 경과시간, 사용토큰수
        result, elapsed, reasoning_tokens = analyze_image(
            image_source=image_source,
            effort=effort,
            detail=detail,
        )

        # 출력부분
        print()
        print('=' * 50)
        print('[ 문서 글자 추출 결과 ]')
        print('=' * 50)
        print(result)
        print('=' * 50)
        print(f'[ 소요시간 ] {elapsed:.2f}초 / [ 추론토큰 ] {reasoning_tokens}')

    except Exception as e:
        print(f'에러코드 : {e}')


if __name__ == '__main__':
    main()