import argparse


def sumar(a, b):
    return a + b


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("a", type=float)
    parser.add_argument("b", type=float)
    args = parser.parse_args()

    print(f"{args.a} + {args.b} = {sumar(args.a, args.b)}")


if __name__ == "__main__":
    main()
