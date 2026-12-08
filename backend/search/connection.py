"""Single shared Elasticsearch client for the whole backend."""
import os

from dotenv import load_dotenv
from elasticsearch import AsyncElasticsearch

load_dotenv()

ES_HOST = os.getenv("ES_HOST") or os.getenv("ELASTICSEARCH_URL") or "http://localhost:9200"

USER_INDEX = "users"
GROUP_INDEX = "groups"
CHALLENGE_INDEX = "challenges"
TESTCASE_INDEX = "testcases"
SUBMISSION_INDEX = "submissions"
LEADERBOARD_INDEX = "leaderboard"
NOTIFICATION_INDEX = "notifications"

es = AsyncElasticsearch(ES_HOST, request_timeout=30, retry_on_timeout=True, max_retries=2)
