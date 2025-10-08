import string
import random

def random_key():
    return ''.join(random.sample(string.ascii_letters + string.digits, 12))
