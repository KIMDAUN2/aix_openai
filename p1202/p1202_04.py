# 3. 요리재료 입력
# 요리 추천
# Pydantic 2개이상 요리추천 / 요리제목, 요리재료, 요리시간, 요리순서
# 모데레이션 활용

import os
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel,Field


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
        description="입력한 재료로 만들 수 있는 추천 요리 2~4개",
    )

load_dotenv()
api_key = os.getenv('open_ai_key')

client =OpenAI(api_key=api_key)

#모더레이션
def is_flagged(text):
    try:
        moderation = client.moderations.create(
            model='omni-moderation-latest',
            input=text
        )
    except Exception as e:
        print(f'에러코드 :{e}')
        raise RuntimeError('모더레이션 체크 실패')
    return moderation.results[0].flagged


# 데이터 입력 받기
def read_safe_request(prompt):
    user_request = input(prompt).strip()
    if not user_request:
        raise ValueError('입력값이 없습니다. 다시 입력하세요.')

    if is_flagged(user_request):
        print('입력값이 위험한 내용입니다. 다시 입력하세요.')
        raise SystemExit(0)

    return user_request


# 모더레이션 검사
try:
    first_request = read_safe_request(
        '첫번째 요리재료를 입력하세요 (예 : 감자,양파, 계란) >>'
    )
    print('첫번째 입력내용 안전검사 : 통과')

except Exception as e :
    print(f'에러코드 :{e}')
    raise SystemExit(0)


# 요리설계 지침
CACHE_POLICY_LINE = (
    "요리는 입력한 재료를 중심으로 구성하고, 소금·설탕·간장·식용유 같은 기본 양념은 추가해도 됩니다. "
    "요리시간은 재료 손질부터 완성까지 걸리는 시간을 분 단위로 적습니다. "
    "요리순서는 초보자도 따라 할 수 있도록 한 단계에 한 가지 동작만 적습니다. "
    "불과 칼을 쓰는 단계에서는 안전을 우선하고, 고기·해산물·계란은 충분히 익히도록 안내합니다."
)    


CACHE_REFERENCE = '\n'.join(
    f'공통요리기준 : {index:02d}:{CACHE_POLICY_LINE}' for index in range(1, 26))


# 모델에게 주는 역할과 규칙
DEVELOPER_GUIDE = f'''
당신은 집에 있는 재료로 요리를 추천하는 요리 전문가입니다.
반드시 RecipeRecommend 스키마를 따릅니다.
서로 다른 요리를 2개 이상 추천하고, 각 요리마다 요리제목, 요리재료, 요리시간(분), 요리순서를 넣습니다.
입력과 관련 없는 재료를 주재료로 임의로 만들지 않습니다.
[ 공통 요리 설계 참고 자료 ]
{CACHE_REFERENCE}
'''.strip()

CACHE_KEY = 'recipe_recommend_v1'



def build_cached_input(user_request: str) -> list[dict[str, object]]:
    return [
        {
            'type': 'message',
            'role': 'developer',
            'content': [
                {
                    'type': 'input_text',
                    'text': DEVELOPER_GUIDE,
                    'prompt_cache_breakpoint': {'mode': 'explicit'},
                    # prompt_cache_breakpoint : 여기까지를 캐시로 저장하라는 뜻
                }
            ],
        },
        {
            'type': 'message',
            'role': 'user',  # 사용자가 입력한 요리재료
            'content': [
                {
                    'type': 'input_text',
                    'text': f'가지고 있는 재료 : {user_request}'
                }
            ],
        },
    ]




# 모델요청
def create_recipe(user_request: str):
    try:
        response = client.responses.parse(
            model='gpt-5.6',
            input=build_cached_input(user_request),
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

# 화면 출력
print_recipe('첫번째 요리 추천', first_recipe)

first_cached_tokens, first_cache_write_tokens = get_cache_metrics(first_response)

print()
print('[첫번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰 : {first_cached_tokens}')
print(f'캐시 쓰기 토큰 : {first_cache_write_tokens}')


# 두번째 요청결과
try:
    # 모더레이션 검사
    second_request = read_safe_request('\n두번째 요리재료를 입력하세요. >> ')
    print('두번째 입력 안전 검사 : 통과')
    # 모델요청
    second_response, second_recipe = create_recipe(second_request)
except Exception as e:
    print(f'에러코드 :{e}')

# 화면 출력
print_recipe('두번째 요리 추천', second_recipe)

second_cached_tokens, second_cache_write_tokens = get_cache_metrics(second_response)

print()
print('[두번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰 : {second_cached_tokens}')
print(f'캐시 쓰기 토큰 : {second_cache_write_tokens}')