def to_marc(number: str, title: str) -> str:
    return f"=035  \\\\$a{number}\n=245  00$a{title}\n"
