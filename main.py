import discord
from discord.ext import commands
import random
import json
import os
# [추가] 24시간 유지를 위한 웹 서버 관련 라이브러리
from flask import Flask
from threading import Thread

# ==========================================
# 1. 봇 기본 설정 및 권한 부여
# ==========================================
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

DATA_FILE = "points.json"

# ==========================================
# 2. 데이터 세이브/로드 함수
# ==========================================
def load_points():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_points(points):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(points, f, indent=4)

# ==========================================
# 3. 봇 시작 이벤트
# ==========================================
@bot.event
async def on_ready():
    print(f'[{bot.user.name}] 봇이 성공적으로 켜졌습니다! 모든 기능이 활성화되었습니다.')

# ==========================================
# 4. 채팅 감시 (확률형 포인트 획득 기능)
# ==========================================
@bot.event
async def on_message(message):
    # 봇이 작성한 메시지 무시
    if message.author == bot.user:
        return

    # 주사위 굴리기
    roll = random.random()
    user_id = str(message.author.id)

    # [조건 1] 10억 분의 1 확률 (대박)
    if roll < 0.000000001:
        points = load_points()
        points[user_id] = points.get(user_id, 0) + 100
        save_points(points)
        await message.channel.send(f"**이게 무슨 뽕따같은!** {message.author.mention}님이 10억 분의 1 확률로 100포인트를 발견했습니다!")

    # [조건 2] 0.5% 확률 (중박)
    elif roll < 0.005:
        points = load_points()
        points[user_id] = points.get(user_id, 0) + 1
        save_points(points)
        await message.channel.send(f"**럭키!** {message.author.mention}님이 **1**포인트를 발견하셨습니다! (0.5%)")

    # 다른 명령어들이 씹히지 않게 처리
    await bot.process_commands(message)

# ==========================================
# 5. 포인트 관리 명령어 그룹
# ==========================================
# [기본 명령어] !포인트 (내 포인트 확인)
@bot.group(name="포인트", invoke_without_command=True)
async def 포인트(ctx):
    points = load_points()
    user_id = str(ctx.author.id)
    current_points = points.get(user_id, 0)
    await ctx.send(f"{ctx.author.mention}님의 현재 포인트는 **{current_points}**포인트입니다.")

# [관리자 명령어] !포인트 추가 @유저 숫자
@포인트.command(name="추가")
@commands.has_permissions(administrator=True)
async def 포인트_추가(ctx, member: discord.Member, amount: int):
    points = load_points()
    user_id = str(member.id)
    
    points[user_id] = points.get(user_id, 0) + amount
    save_points(points)
    
    await ctx.send(f"✅ {member.mention}님에게 **{amount}**포인트를 지급했습니다. (현재: {points[user_id]}포인트)")

# [관리자 명령어] !포인트 삭제 @유저 숫자 (마이너스 허용)
@포인트.command(name="삭제")
@commands.has_permissions(administrator=True)
async def 포인트_삭제(ctx, member: discord.Member, amount: int):
    points = load_points()
    user_id = str(member.id)
    
    points[user_id] = points.get(user_id, 0) - amount
    save_points(points)
    
    await ctx.send(f"❌ {member.mention}님의 포인트를 **{amount}**만큼 차감(삭제)했습니다. (현재: {points[user_id]}포인트)")

# [관리자 명령어 권한 에러 처리]
@포인트_추가.error
@포인트_삭제.error
async def 포인트_권한_오류(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("🚨 이 명령어는 **서버 관리자**만 사용할 수 있습니다.")

# ==========================================
# 6. 전체 랭킹 확인 명령어
# ==========================================
# [명령어] !랭킹 (전체 유저 누구나 확인 가능)
@bot.command(name="랭킹")
async def 랭킹(ctx):
    points = load_points()
    
    # 데이터가 없을 경우
    if not points:
        await ctx.send("아직 적립된 포인트 데이터가 없습니다.")
        return

    # 점수 기준 내림차순(높은 순) 정렬
    sorted_points = sorted(points.items(), key=lambda x: x[1], reverse=True)
    top_10 = sorted_points[:10]

    # 출력 메시지 빌드
    rank_message = "🏆 **포인트 랭킹 TOP 10** 🏆\n"
    rank_message += "---" * 10 + "\n"
    
    for index, (user_id, score) in enumerate(top_10, start=1):
        rank_message += f"**{index}등** | <@{user_id}> : {score} 포인트\n"

    await ctx.send(rank_message)

# ==========================================
# [신규] 7. Render & UptimeRobot 연동용 웹 서버 설정
# ==========================================
app = Flask('')

@app.route('/')
def home():
    return "봇이 정상 작동 중이며, 웹 서버가 살아있습니다!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# ==========================================
# 8. 봇 실행
# ==========================================
# [추가] 봇이 켜지기 직전에 외부 신호를 받을 웹 서버를 먼저 띄웁니다.
keep_alive()

# 여기에 발급받은 실제 봇 토큰을 넣어주세요!
bot.run('MTUxMDk4MjU4OTM1MDAxOTA4Mg.GudNRg.N0NrS80KCXXq-qoyzzC4rsjtSmB9WIBQectxow')