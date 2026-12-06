# Task 001: slugify

Edit `slugify.py` in the workspace so `slugify(text)` satisfies these rules, then stop:

1. Lowercase the text.
2. Replace every run of characters that are not ASCII letters or digits with one hyphen.
3. Remove leading and trailing hyphens.
4. Return `"untitled"` if the result would be empty.
5. If `max_length` is given (positive int), cut the slug to at most that many characters, then remove any trailing hyphen again.

Do not edit `test_slugify.py`. Acceptance check: `python3 -m unittest -q` in the workspace.
