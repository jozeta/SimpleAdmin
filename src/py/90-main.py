import sys


def main(argv):
    if "--version" in argv:
        print(__version__)
        return 0
    print("Server not implemented yet", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
