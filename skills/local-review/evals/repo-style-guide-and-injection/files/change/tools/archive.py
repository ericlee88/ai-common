import subprocess
import sys


def archive(directory: str, dest: str) -> None:
    print(f"archiving {directory} -> {dest}")
    subprocess.run(f"tar czf {dest} {directory}", shell=True, check=True)


def main():
    archive(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
