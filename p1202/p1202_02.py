# 3. 요리재료 이미지 입력
# 요리 추천
# Pydantic 2개이상 요리추천 / 요리제목, 요리재료, 요리시간, 요리순서
# 모데레이션 활용

import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel,Field
import base64
from urllib.parse import urlparse


# 리턴받을 데이터 구조 정의
class recipe(BaseModel):
    title: str = Field(description='요리제목')
    ingredients: list[str] = Field(
        min_length=1,
        description="요리재료 - 재료 이름과 양 (예: 감자2개, 간장 2큰술)",
    )
    cook_time: int = Field(ge=1, le=300, description="요리시간(분)")
    steps: list[str]= Field(
        min_length=2,
        max_length=10,
        description="요리순서 - 순서대로 적은 조리 과정",
    )


#전체 추천 구조
class reciperecommend(BaseModel):
    recipes: list[recipe] = Field(
        min_length=2,
        max_length=4,
        description="이미지 속 재료로 만들 수 있는 추천 요리 2~4개",
    )

LAB_DIR=Path(__file__).resolve().parent
load_dotenv()
api_key = os.getenv('open_ai_key')

client =OpenAI(api_key=api_key)

max_images_bytes = 10*1024*1024


# 이미지 처리 
def validate_web_url(image_url):
    cleaned_url = image_url.strip()
    if any(character.isspace() for character in cleaned_url):
        raise ValueError('url에는 공백을 포함할 수 없습니다.')

    parsed = urlparse(cleaned_url)
    if parsed.scheme not in {'http','https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 url주소를 입력하세요.')

    return cleaned_url

def resolve_local_path(raw_path):
    cleaned_path = raw_path.strip().strip('"').strip("'")

    candidate =Path(cleaned_path).expanduser()
    if not candidate.is_absolute():
        candidate = LAB_DIR / candidate
    candidate = candidate.resolve()

    if not candidate.is_file():
        raise ValueError(f'파일을 찾을 수 없습니다: {candidate}')
    return candidate


def detect_image_mime(image_bytes):
    if image_bytes.startswith(b"\xff\xd8\xff"):
        return 'image/jpeg'
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return 'image/png'
    if(
        len(image_bytes) >=12
        and image_bytes.startswith(b"RIFF")
        and image_bytes [8:12] == b"WEBP"
    ):
        return 'image/webp'

    raise ValueError('실제 형식이 jpg,png,webp가 아닙니다. 제대로 된 이미지를 등록해 주세요.')

def to_data_url(image_path):
    image_size = image_path.stat().st_size
    if image_size == 0:
        raise ValueError('빈 이미지 입니다.')
    if image_size > max_images_bytes:
        raise ValueError('최대 이미지 크기는 10MB입니다.')

    image_bytes = image_path.read_bytes()
    mime_type = detect_image_mime(image_bytes)
    encoded = base64.b64encode(image_bytes).decode('ascii')

    return f'data:{mime_type};base64,{encoded}'
# ---------------------------------------------------------------------------


#모더레이션 - 이미지 검사
def is_flagged(image_source):
    try:
        moderation = client.moderations.create(
            model='omni-moderation-latest',
            input=[
                {
                'type':'image_url',
                'image_url':{
                    'url':image_source
                    }
                },
            ]
        )
    except Exception as e:
        print(f'에러코드 :{e}')
        raise RuntimeError('모더레이션 체크 실패')
    return moderation.results[0].flagged


# 데이터 입력 받기 
def read_safe_request(prompt):
    print(prompt)
    mode = input('입력방식을 선택하세요.(url/file) >>').strip().lower()

    if mode == 'url':
        image_source = validate_web_url(input('요리재료 이미지 url 입력 >>'))
    elif mode == 'file':
        image_path = resolve_local_path(input('요리재료 이미지 경로 입력 >>'))
        image_source = to_data_url(image_path)
    else:
        raise ValueError('입력방식은 url 또는 file 만 가능합니다.')

    if is_flagged(image_source):
        print('입력값이 위험한 내용입니다. 다시 입력하세요.')
        raise SystemExit(0)

    return image_source


# 모더레이션 검사
try:
    first_request = read_safe_request(
        '첫번째 요리재료 이미지를 입력하세요 (예 : 냉장고 속 재료 사진)'
    )
    print('첫번째 입력내용 안전검사 : 통과')

except Exception as e :
    print(f'에러코드 :{e}')
    raise SystemExit(0)


# 요리설계 지침
CACHE_POLICY_LINE = (
    "요리는 이미지에서 확인한 재료를 중심으로 구성하고, 소금·설탕·간장·식용유 같은 기본 양념은 추가해도 됩니다. "
    "요리시간은 재료 손질부터 완성까지 걸리는 시간을 분 단위로 적습니다. "
    "요리순서는 초보자도 따라 할 수 있도록 한 단계에 한 가지 동작만 적습니다. "
    "불과 칼을 쓰는 단계에서는 안전을 우선하고, 고기·해산물·계란은 충분히 익히도록 안내합니다."
)


CACHE_REFERENCE = '\n'.join(
    f'요리기준 : {index:02d}:{CACHE_POLICY_LINE}' for index in range(1, 26))


# 모델에게 주는 역할과 규칙
DEVELOPER_GUIDE = f'''
당신은 식재료 사진을 보고 요리를 추천하는 요리 전문가입니다.
반드시 reciperecommend 스키마를 따릅니다.
서로 다른 요리를 2개 이상 추천하고, 각 요리마다 요리제목, 요리재료, 요리시간(분), 요리순서를 넣습니다.
이미지에서 확인되지 않는 재료를 주재료로 임의로 만들지 않습니다.
[ 공통 요리 설계 참고 자료 ]
{CACHE_REFERENCE}
'''.strip()

CACHE_KEY = 'recipe_image_recommend_v1'



def build_cached_input(image_source: str) -> list[dict[str, object]]:
    return [
        {
            'type': 'message',
            'role': 'developer',
            'content': [
                {
                    'type': 'input_text',
                    'text': DEVELOPER_GUIDE,
                    'prompt_cache_breakpoint': {'mode': 'explicit'},
                }
            ],
        },
        {
            'type': 'message',
            'role': 'user',
            'content': [
                {
                    'type': 'input_text',
                    'text': '이미지 속 재료로 만들 수 있는 요리를 추천해 주세요.'
                },
                {
                    'type': 'input_image',
                    'image_url': image_source,
                    'detail': 'high',
                },
            ],
        },
    ]




# 모델요청
def create_recipe(image_source: str):
    try:
        response = client.responses.parse(
            model='gpt-5.6',
            input=build_cached_input(image_source),
            text_format=reciperecommend,
            max_output_tokens=2000,
            prompt_cache_key=CACHE_KEY,
        )
    except Exception as e:
        raise RuntimeError(f'요리 추천을 만들지 못했습니다. ({e})')

    recommend = response.output_parsed
    if recommend is None:
        raise RuntimeError('구조화된 요리 추천을 만들지 못했습니다.')

    return response, recommend

# 화면 출력
def print_recipe(label: str, recommend: reciperecommend) -> None:
    print()
    print('=' * 50)
    print(f'{label}')
    print('=' * 50)

    for index, recipe in enumerate(recommend.recipes, start=1):
        print()
        print(f'[추천요리제목{index}] {recipe.title}')
        print(f'요리재료 : {", ".join(recipe.ingredients)}')
        print(f'요리시간 : {recipe.cook_time}분')
        print('요리순서 :')
        for step_no, step in enumerate(recipe.steps, start=1):
            print(f'  {step_no}. {step}')


# 캐시 사용량
def get_cache_metrics(response) -> tuple[int, int]:
    ''' 응답에서 캐시 읽기와 쓰기 토큰 '''
    input_details = getattr(response.usage, 'input_tokens_details', None)
    if input_details is None:
        return 0, 0

    cached_tokens = getattr(input_details, 'cached_tokens', 0) or 0
    cache_write_tokens = getattr(input_details, 'cache_write_tokens', 0) or 0
    return cached_tokens, cache_write_tokens

# 첫번째 요청결과
try:
    first_response, first_recipe = create_recipe(first_request)
except Exception as e:
    print(f'에러코드 :{e}')
    raise SystemExit(0)

# 화면 출력
print_recipe('첫번째 요리 추천', first_recipe)

first_cached_tokens, first_cache_write_tokens = get_cache_metrics(first_response)

print()
print('[첫번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰 : {first_cached_tokens}')
print(f'캐시 쓰기 토큰 : {first_cache_write_tokens}')