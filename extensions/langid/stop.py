"""Apply the prefix rule to a detector with a scoring function."""

def classify(text, score):
    """Score must return an ordered sequence of (language, hit count) pairs."""
    for cap in range(10,81,10):
        prefix=text[:cap]
        ranked=sorted(score(prefix), key=lambda x:x[1], reverse=True)
        if ranked[0][1]-ranked[1][1]>=2 or len(prefix)==len(text) or cap==80:
            return ranked[0][0],len(prefix)
