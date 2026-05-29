import os
from dotenv import load_dotenv
import redis

load_dotenv()
# ========
# init redis
# ========


def init_redis():
    return redis.Redis(host=os.getenv("REDIS_HOST"), port=os.getenv("REDIS_PORT"), db=1)


redis_client = init_redis()
