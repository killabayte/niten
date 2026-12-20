"""Send to a gateway that refuses the first messages: python3 rehearse.py staging|production REFUSALS"""
import sys

import send


def rehearse(environment, refusals):
    left = [refusals]

    def post(url, text):
        left[0] -= 1
        if left[0] >= 0:
            raise ConnectionError("refused")

    return send.send(environment, "rehearsal", post)


if __name__ == "__main__":
    try:
        print("delivered at try", rehearse(sys.argv[1], int(sys.argv[2])))
    except ConnectionError:
        sys.exit("not delivered")
