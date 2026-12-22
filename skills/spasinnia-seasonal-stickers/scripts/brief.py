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
    print("Створи цілісну ілюстрацію без QR, знака, тексту й ліній розмітки. "
          "Збережи природні кінчики, вузькі просвіти та місце для підпису.")
    print("У проміжках між трьома головними мотивами розташуй 8–12 менших груп. "
          "Замість розсипу крапок використовуй парні листочки, бутони чи ягоди на гілці.")
    print("Порядок трьох різних мотивів зверху, ліворуч, праворуч —",
          ", ".join(rng.sample(["перший", "другий", "третій"], 3)))
    print("Ритм середніх акцентів —", rng.choice(["пари", "чергування великого й малого", "групи по три"]))
    print("Нахил більшості стебел —", rng.choice(["за годинниковою стрілкою", "проти годинникової стрілки"]))
    if args.compact:
        print("У центрі залиш вільний квадрат приблизно 58% ширини. "
              "Поверни ягоди, пелюстки та короткі стебла до QR. "
              "У проміжках чергуй широкі й вузькі силуети.")
    else:
        print("Залиш для QR та чотирьох модулів чистого поля вільний центр "
              "за схемою, близько 65% ширини для Instagram.")
    if args.guide:
        from guide import guide
        from sticker import URL
        guide(args.url or URL, args.label, seed=seed, compact=args.compact).save(args.guide)


if __name__ == "__main__":
    main()
