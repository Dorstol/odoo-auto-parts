import re

# Part numbers are Latin, but they are often typed on a Cyrillic keyboard layout by mistake.
CYRILLIC_LOOKALIKES = str.maketrans('АВЕКМНОРСТХУІ', 'ABEKMHOPCTXYI')
NON_ALPHANUMERIC = re.compile(r'[\W_]+')


def normalize_part_number(value):
    if not value:
        return ''
    return NON_ALPHANUMERIC.sub('', value).upper().translate(CYRILLIC_LOOKALIKES)
