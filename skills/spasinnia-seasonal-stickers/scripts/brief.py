"""Generate a fresh art direction for each illustration."""
import random
import secrets
import sys

seed = secrets.randbits(32)
rng = random.Random(seed)
print("seed =", seed)
print("Типовий стиль за відсутності інших побажань — тепла сімейна листівка, декоративна акварель, природні пропорції, без дитячої мультяшності.")
print(" ".join(sys.argv[1:]))
print("Акценти на циферблаті:", rng.sample([1, 3, 5, 7, 9, 11], 3))
print("Ритм:", rng.choice(["пари", "чергування великого й малого", "групи по три"]))
print("Напрям:", rng.choice(["за годинниковою стрілкою", "проти годинникової стрілки"]))
