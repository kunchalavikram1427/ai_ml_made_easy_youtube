"""semcache.py: a semantic answer cache in Redis. A new question reuses a stored answer
when its embedding is within THRESHOLD cosine distance of a question answered before."""
import os, re, struct, uuid
import redis

r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://cache:6379"), decode_responses=True)
TTL = int(os.environ.get("CACHE_TTL_S", "86400"))


def blob(vector):
    return struct.pack(f"{len(vector)}f", *vector)


def reset():
    """Drop the index and every stored answer, then create an empty index."""
    try:
        r.execute_command("FT.DROPINDEX", "answers", "DD")
    except redis.ResponseError:
        pass
    r.execute_command("FT.CREATE", "answers", "ON", "HASH", "PREFIX", "1", "ans:", "SCHEMA",
                      "version", "TAG", "vec", "VECTOR", "FLAT", "6",
                      "TYPE", "FLOAT32", "DIM", "768", "DISTANCE_METRIC", "COSINE")


def details(question):
    """Numbers and weekdays: the words an embedding barely notices but that change the answer."""
    return sorted(re.findall(r"\d+|monday|tuesday|wednesday|thursday|friday|saturday|sunday", question.lower()))


def lookup(vector, threshold, question=None, version="v1"):
    """Return the closest stored answer, or None if it is further than threshold.
    With question set, also return None when its numbers or weekdays differ from the stored question's."""
    res = r.execute_command("FT.SEARCH", "answers", f"(@version:{{{version}}})=>[KNN 1 @vec $v AS distance]",
                            "PARAMS", "2", "v", blob(vector), "SORTBY", "distance",
                            "RETURN", "5", "question", "answer", "intent", "tokens", "distance", "DIALECT", "2")
    if not res["results"]:
        return None
    hit = res["results"][0]["extra_attributes"]
    hit["distance"] = float(hit["distance"])
    if hit["distance"] > threshold or (question and details(question) != details(hit["question"])):
        return None
    return hit


def store(vector, question, answer, intent="", version="v1", tokens=0):
    key = f"ans:{uuid.uuid4().hex[:12]}"
    r.hset(key, mapping={"question": question, "answer": answer, "intent": intent, "version": version,
                         "tokens": tokens, "vec": blob(vector)})
    r.expire(key, TTL)
