"""Generate a new art direction and, optionally, a matching placement guide."""
import argparse
import random
import secrets


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request", nargs="+")
    parser.add_argument("--guide", help="Шлях до схеми розміщення PNG")
    parser.add_argument("--url")
    parser.add_argument("--label")
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args()
    seed = secrets.randbits(32)
    rng = random.Random(seed)
    print("seed =", seed)
    print(" ".join(args.request))
    print("Композиція з цілих мотивів навколо QR. Збережи природні кінчики та проміжки.")
    print("Порядок трьох різних мотивів зверху, ліворуч, праворуч —",
          ", ".join(rng.sample(["перший", "другий", "третій"], 3)))
    print("Ритм середніх акцентів —", rng.choice(["пари", "чергування великого й малого", "групи по три"]))
    print("Нахил більшості стебел —", rng.choice(["за годинниковою стрілкою", "проти годинникової стрілки"]))
    if args.compact:
        print("У центрі залиш вільний квадрат приблизно 58% ширини. "
              "Поверни ягоди, пелюстки та короткі стебла до QR. "
              "Колірні акценти розмісти у внутрішніх проміжках, зі зміною ритму.")
    if args.guide:
        from guide import guide
        from sticker import URL
        guide(args.url or URL, args.label, seed=seed, compact=args.compact).save(args.guide)


if __name__ == "__main__":
    main()
