import argparse


def sumar(a, b):
    """Calcula la suma de dos números."""
    return a + b


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Suma dos números.")
    parser.add_argument("a", type=float, help="Primer número")
    parser.add_argument("b", type=float, help="Segundo número")
    args = parser.parse_args()

    resultado = sumar(args.a, args.b)
    print(f"{args.a} + {args.b} = {resultado}")
