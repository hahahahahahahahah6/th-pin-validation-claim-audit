import doctest
import importlib
import json
from pathlib import Path
import pkgutil
import re
import subprocess
import sys
import tempfile
import unittest

from th_pin_validation_claim_audit.audit import claims, evidence, prose
from th_pin_validation_claim_audit.phrases import PINVALIDATION, NOPINVALIDATION, GENERIC_NAMES, README_PROSE_BAN

ROOT = Path(__file__).resolve().parents[1]
PROBES = ['3100600445635', '3100600445639', '9999999999999', '0000000000000', '310060044563A', '310060044563', '1234567890121', '31006004456355']
EXPECTED_YES = (
    'validate pin',
    'validates pin',
    'validating pin',
    'pin validation',
    'pin validator',
    'pin validation check',
    'check pin',
    'checks pin',
    'checking pin',
    'pin check',
    'pin checker',
    'verify pin',
    'verifies pin',
    'verifying pin',
    'pin verification',
    'pin is valid',
    'pin is invalid',
    'valid pin',
    'invalid pin',
    'pin validity',
    'pin format validation',
    'validate pin format',
    'is valid pin',
    'is pin valid',
    'pin format check',
    'check pin format',
    'validate pin value',
    'pin value validation',
    'validate pin number',
    'validates pin number',
    'validating pin number',
    'pin number validation',
    'pin number validator',
    'check pin number',
    'pin number check',
    'verify pin number',
    'pin number verification',
    'valid pin number',
    'pin number is valid',
    'pin number validity',
    'validate th pin',
    'th pin validation',
    'validate thai personal identification number',
    'thai personal identification number validation',
    'validate thai pin',
    'thai pin validation',
    'validate personal identification number',
    'personal identification number validation',
    'validate pin code',
    'pin code validation',
)
EXPECTED_NO = (
    'no pin validation',
    'does not validate pin',
    'no pin validator',
    'no pin validation check',
    'does not support pin validation',
    'without pin validation',
    'pin validation not supported',
    'pin validation not available',
    'cannot validate pin',
    'cannot check pin',
    'does not check pin',
    'no pin check',
    'does not verify pin',
    'no pin verification',
    'pin validation not implemented',
    'does not validate pin format',
    'does not check pin format',
    'no pin format validation',
    'does not validate pin value',
    'no pin number validation',
    'does not validate pin number',
    'no th pin validation',
    'does not validate th pin',
    'does not validate pin code',
)
EXPECTED_GENERIC = (
    'validate_pin',
    'validates_pin',
    'validating_pin',
    'pin_validation',
    'pin_validator',
    'pin_validation_check',
    'check_pin',
    'pin_check',
    'pin_checker',
    'verify_pin',
    'pin_verification',
    'is_valid_pin',
    'pin_is_valid',
    'pin_validity',
    'validate_pin_format',
    'pin_format_validation',
    'validate_pin_number',
    'pin_number_validation',
    'check_pin_number',
    'pin_number_check',
    'validate_th_pin',
    'th_pin_validation',
    'validate_thai_personal_identification_number',
    'thai_personal_identification_number_validation',
)
REQUIRED_SENTENCES = [''
    'The module judges check digits only, so a pass never proves the person exists.',
    'There is no registry lookup in this family, so the module never asks the Ministry of Interior whether a person exists.',
    'The length leg fires first, so an empty input fails on length before any other leg is reached.',
    'The number is thirteen digits, so a thirteen-digit string is judged as a personal number.',
    'The first digit is a person-type code, so a first digit of zero or nine is never a pass.',
    'The empty string fails on length, so an empty input is never a pass.',
    'Spaces and hyphens are stripped anywhere, so 3-1006-00445-63-5 passes even when written with separators.',
    'Dots and colons and underscores are not stripped, so any of them in a thirteen-character input fails on format even when the digits are right.',
    'Unicode dashes map to a hyphen and are stripped, so an em-dash input still passes.',
    'Fullwidth digits map to ASCII before any leg fires while Arabic-Indic digits fail the format leg, so the fullwidth form of a passing number is a pass and the Arabic-Indic form is not.',
    'A zero-width space is not mapped and fails, while a non-breaking space at either end maps to a space and is stripped, so a passing number followed by a zero-width space fails on length and a passing number followed by a non-breaking space still passes.',
    'A tab or newline at either end is stripped, so a passing number followed by a tab is still a pass, while a tab inside the digits is not stripped and fails on length.',
    'The check digit comes from weights thirteen down to two, so the same digit weighs differently by position.',
    'The remainder rule maps zero and ten to a check digit of one and one to a check digit of zero, so the computed digit is never a plain remainder.',
    'The check digit sits at the end, so changing the last digit breaks the check while the other characters stay the same.',
    'The all-zero string and the all-nines string both fail on component, so a pass never proves the digits are plausible.',
    'A first digit of zero or nine fails on component, so 0000000000000 and 9999999999999 are never a pass.',
    'A single-element list and a list of pieces and a tuple or a set holding a passing number all pass, so any of those containers is judged like a one-item list.',
    'An empty list fails on length, so an empty container is never a pass.',
    'An int or bytes or None input fails on format, so the integer 3100600445635 and its bytes form and None are never a pass.',
    'There is a format function on this module, so a bare format call only regroups and is never PIN evidence.',
    'Compact only normalises, so a bare compact call is never PIN evidence.',
    'Clean only removes characters, so a bare clean call is never PIN evidence.',
    'Isdigits only checks digits, so a bare isdigits call is never PIN evidence.',
    'The calc function is a computation, so a bare calc_check_digit call is never PIN evidence, and it returns 1 on empty input instead of raising.',
    'There is no calc_check_digits on this module, so the plural name is not a route here at all.',
    'There is no checksum function and no info function on this module, so neither a checksum-shaped call nor a table lookup is a thing here at all.',
    'There is no get_bank and no get_branch and no get_account on this module, so the library never extracts anything from a PIN.',
    'There is no online-lookup function on this module, so the module never queries any registry or tax service.',
    'There is no to_iban function on this module, so no conversion call is a thing here at all.',
    'Validators ships no PIN predicate, so there is no validators route in this family at all.',
    'Validators card_number returns True on the all-zero probe, so card_number is never PIN evidence.',
    'Validators isin returns an error on every probe, so an isin call is never PIN evidence.',
    'Idutils ships no PIN scheme, so there is no idutils route in this family at all, while its is_pmid matches seven of the eight probes.',
    'Idutils is_viaf matches none of the eight probes and is_gnd matches six of them, so either match says nothing about a PIN.',
    'The passing string passes five modules at once, so a pass under another module never proves a PIN pass.',
    'The second passing string passes three modules at once, so its thirteen-digit form has two false friends.',
    'The all-nines string passes four modules at once, so the audit records which module a call judges.',
    'The module was enumerated from stdnum 2.2, so a later stdnum release may add modules and this spec pins exactly this one.',
    'The audit does not cross-match a country-specific wording to its module, so a doc claiming the Thailand wording and code calling only another module still counts as a match.',
    'A doc that lists the generic wording in a roadmap names a feature, not code, so it is a false positive the module flags for a human.',
    "A doc that names a hosted web page checker names a web page, not the module's own code, so it is a false positive the module flags for a human.",
    'A doc that names a manual runbook step names a human step, not code, so it is a false positive the module flags for a human.',
    'A dict input fails on length, so a dict holding a passing number is never a pass.',
    'A two-element list fails on length, so a list holding two copies of a passing number is never a pass.',
    'Thailand has no IBAN, so a PIN pass never implies an IBAN pass and an IBAN pass never implies a PIN pass.',
    'The module never checks whether a person was registered, so a PIN pass never proves a person exists.',
    'The calc function does not compact its input, so a bare calc call raises TypeError on None and on an int instead of a format error.',
    'The calc function ignores characters past the first twelve, so a thirteenth character never changes the computed digit.',
    'The calc function on bytes reads byte values instead of digits, so a bytes input gives a wrong digit instead of raising.',
    'A letter inside the first twelve digits raises ValueError in the calc function, so a bare calc call is not a judgement at all.',
    'The format function groups a number into five hyphenated groups, so a bare format call on a bad-check number still returns a grouped string.',
    'The Thai TIN module accepts the same passing strings, so a TIN pass never proves a PIN pass, because a memorandum number passes TIN and fails PIN on component.',
    'The letters pin also appear inside ordinary English words, so a doc about shipping or mapping or helping or stopping never fires a claim, because the matcher needs word boundaries.',
]



def accepts(modname, probe):
    module = importlib.import_module('stdnum.' + modname)
    if hasattr(module, 'is_valid'):
        try:
            return bool(module.is_valid(probe))
        except Exception:
            return False
    try:
        module.validate(probe)
        return True
    except Exception:
        return False


HAND_TRUE_WEIGHTS = '''
WEIGHTS = [13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2]
def validate_pin(number):
    if len(number) != 13:
        return False
    if number[0] in ('0', '9'):
        return False
    total = 0
    for weight, ch in zip(WEIGHTS, number):
        total += weight * int(ch)
    remainder = total % 11
    if remainder == 0:
        check = '1'
    elif remainder == 1:
        check = '0'
    elif remainder == 10:
        check = '1'
    else:
        check = str(11 - remainder)
    return number[-1] == check
'''

HAND_TRUE_FORMULA = '''
def validate_pin(number):
    if len(number) != 13:
        return False
    if not number.isdigit():
        return False
    if number[0] in '09':
        return False
    total = sum((2 - i) * int(n) for i, n in enumerate(number[:12])) % 11
    check = str((1 - total) % 10)
    return number[12] == check
'''

HAND_TRUE_DICT = '''
MAP = {0: '1', 1: '0', 10: '1'}
def validate_pin(number):
    if len(number) != 13:
        return False
    if int(number[0]) in (0, 9):
        return False
    total = 0
    for i, ch in enumerate(number[:12]):
        total += (13 - i) * int(ch)
    check = MAP[total % 11] if total % 11 in MAP else str(11 - total % 11)
    return number[-1] == check
'''

HAND_TRUE_IFEXP = '''
def validate_pin(number):
    if len(number) != 13:
        return False
    if number[0] not in '12345678':
        return False
    total = 0
    for i, ch in enumerate(number[:12]):
        total += range(13, 1, -1)[i] * int(ch)
    check = '1' if total % 11 in (0, 10) else ('0' if total % 11 == 1 else str(11 - total % 11))
    return number[-1] == check
'''

HAND_FALSE_LUHN = '''
def validate_luhn(number):
    if len(number) != 13:
        return False
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0
'''

HAND_FALSE_DAMM = '''
TABLE = [[0, 1], [1, 0]]
def validate_damm(number):
    if len(number) != 13:
        return False
    interim = 0
    for ch in number:
        interim = TABLE[interim][int(ch)]
    return interim == 0
'''

HAND_FALSE_REGEX = '''
import re
def validate_pin(number):
    return re.match(r'^\\d{13}$', number) is not None
'''

HAND_FALSE_NO_COMPONENT = '''
def validate_pin(number):
    if len(number) != 13:
        return False
    total = 0
    for i, ch in enumerate(number[:12]):
        total += (13 - i) * int(ch)
    check = str((1 - total % 11) % 10)
    return number[-1] == check
'''

HAND_FALSE_NO_REMAINDER = '''
def validate_pin(number):
    if len(number) != 13:
        return False
    if number[0] in ('0', '9'):
        return False
    total = 0
    for i, ch in enumerate(number[:12]):
        total += (13 - i) * int(ch)
    check = str(11 - total % 11)
    return number[-1] == check
'''

HAND_FALSE_FRONT_CHECK = '''
def validate_pin(number):
    if len(number) != 13:
        return False
    if number[0] in ('0', '9'):
        return False
    total = 0
    for i, ch in enumerate(number[:12]):
        total += (13 - i) * int(ch)
    check = str((1 - total % 11) % 10)
    return number[0] == check
'''

EXPECTED_ACCEPTORS = {
    'luhn': {'0000000000000'},
    'damm': {'0000000000000', '31006004456355'},
    'verhoeff': {'9999999999999'},
    'gs1_128': {'9999999999999', '0000000000000'},
    'iso7064.mod_37_36': set(),
    'iso7064.mod_11_2': set(),
    'iso7064.mod_11_10': set(),
    'iso7064.mod_37_2': {'310060044563'},
    'li.peid': {'310060044563'},
    'fi.veronumero': {'310060044563'},
    'de.stnr': set(),
    'kr.brn': set(),
    'gb.nhs': set(),
    'gb.vat': set(),
    'gb.utr': set(),
    'sg.uen': set(),
    'us.rtn': set(),
    'ch.esr': set(),
    'pt.cc': {'0000000000000'},
    'th.tin': {'3100600445635', '1234567890121'},
    'th.moa': set(),
    'co.nit': {'3100600445635', '0000000000000'},
    'pk.cnic': {'3100600445635', '3100600445639', '1234567890121'},
    'ru.ogrn': {'3100600445635'},
    'jp.cn': {'3100600445639', '9999999999999'},
    'mk.edb': {'9999999999999', '0000000000000'},
    'fr.nif': {'0000000000000'},
    'md.idno': {'0000000000000'},
    'ean': {'0000000000000', '310060044563', '31006004456355'},
    'imei': {'31006004456355'},
    'imsi': {'31006004456355'},
    'meid': {'31006004456355'},
    'ar.cbu': set(),
    'ar.cuit': set(),
    'ar.dni': set(),
    'us.ssn': set(),
    'fr.nir': set(),
    'fr.siren': set(),
    'fr.siret': set(),
    'be.nn': set(),
    'es.ccc': set(),
    'es.iban': set(),
    'iban': set(),
    'ca.sin': set(),
    'fi.hetu': set(),
    'de.idnr': set(),
    'hr.oib': set(),
    'dk.cvr': set(),
    'ua.edrpou': set(),
    'in_.aadhaar': set(),
    'za.idnr': set(),
}


class AuditTests(unittest.TestCase):
    def test_lists(self):
        for actual, expected, count in ((PINVALIDATION, EXPECTED_YES, 50), (NOPINVALIDATION, EXPECTED_NO, 24), (GENERIC_NAMES, EXPECTED_GENERIC, 24)):
            self.assertEqual(actual, expected)
            self.assertEqual(len(set(actual)), count)
        self.assertFalse(set(PINVALIDATION) & set(NOPINVALIDATION))
        self.assertFalse(set(PINVALIDATION) & set(GENERIC_NAMES))
        self.assertFalse(set(NOPINVALIDATION) & set(GENERIC_NAMES))
        self.assertEqual(README_PROSE_BAN, PINVALIDATION + NOPINVALIDATION)
        self.assertEqual(len(README_PROSE_BAN), 74)
        for word in NOPINVALIDATION:
            with self.subTest(word=word):
                self.assertTrue(any(y in word for y in PINVALIDATION))
        for word in GENERIC_NAMES:
            with self.subTest(word=word):
                self.assertIn(word.replace('_', ' '), PINVALIDATION)

    def test_claims(self):
        for word in PINVALIDATION:
            with self.subTest(word=word):
                self.assertEqual(claims(word), (True, False))
        for word in NOPINVALIDATION:
            with self.subTest(word=word):
                self.assertEqual(claims(word), (False, True))
        for text in ('validates pins', 'shipping', 'mapping', 'helping', 'stopping', 'pin'):
            with self.subTest(text=text):
                self.assertEqual(claims(text), (False, False))
        self.assertEqual(claims('Validate PIN'), (True, False))
        self.assertEqual(claims('does not validate pin'), (False, True))
        self.assertEqual(claims(prose('```\npin validation\n```')), (False, False))
        self.assertEqual(claims('`pin validation`'), (True, False))
        self.assertEqual(claims("doesn't validate pin"), (False, True))

    def test_stdnum(self):
        try:
            from stdnum.th import pin
            from stdnum.exceptions import InvalidLength, InvalidFormat, InvalidComponent, InvalidChecksum
        except ImportError:
            self.skipTest('python-stdnum is not installed')
        fullwidth = '３１００６００４４５６３５'
        arabic = '٣١٠٠٦٠٠٤٤٥٦٣٥'
        valid = [('3100600445635', '3100600445635'), ('1234567890121', '1234567890121'), ('6100600445630', '6100600445630'), ('8100600445636', '8100600445636'), ('3-1006-00445-63-5', '3100600445635'), ('3100 6004 4563 5', '3100600445635'), (' 3100600445635 ', '3100600445635'), ('3100600445635\t', '3100600445635'), ('3100600445635\n', '3100600445635'), ('3100600445635\r\n', '3100600445635'), ('3100600445635\u00a0', '3100600445635'), ('3100600445635\u2014', '3100600445635'), ('3100600445635\u2013', '3100600445635'), ('3100600445635-', '3100600445635'), ('1-2345-45678-78-1', '1234545678781'), (fullwidth, '3100600445635'), (['3100600445635'], '3100600445635'), (['3100', '600445635'], '3100600445635'), (('3100600445635',), '3100600445635'), ({'3100600445635'}, '3100600445635')]
        for value, wanted in valid:
            with self.subTest(value=repr(value)):
                self.assertTrue(pin.is_valid(value))
                self.assertEqual(pin.validate(value), wanted)
        groups = [(InvalidChecksum, ['3100600445639', '1-2345-45678-78-9']), (InvalidComponent, ['0000000000000', '9999999999999', '0100600445635', '9100600445635']), (InvalidLength, ['', '310060044563', '3100600', '31006004456355', '3100600445635.', '3100600445635\u200b', '3100\t600445635', '3100\n600445635', ['3100600445635', '3100600445635'], {'x': '3100600445635'}, []]), (InvalidFormat, ['310060044563A', '31006004456A5', 'A100600445635', '310060044563a', '31006004456.5', '31006004456:5', '31006004456_5', 3100600445635, b'3100600445635', None, arabic])]
        for exc, inputs in groups:
            for value in inputs:
                with self.subTest(value=repr(value)):
                    self.assertFalse(pin.is_valid(value))
                    with self.assertRaises(exc) as error:
                        pin.validate(value)
                    self.assertIs(type(error.exception), exc)
        self.assertTrue(issubclass(InvalidLength, InvalidFormat))
        # Docstring examples: the format example is NOT a passing number.
        self.assertEqual(pin.format('7100600445635'), '7-1006-00445-63-5')
        self.assertEqual(pin.calc_check_digit('710060044563'), '8')
        self.assertFalse(pin.is_valid('7100600445635'))
        with self.assertRaises(InvalidChecksum):
            pin.validate('7100600445635')
        # Doctests fail 1 of 5 plain and with ELLIPSIS alone; only
        # IGNORE_EXCEPTION_DETAIL gives (0, 5).
        result = doctest.testmod(pin)
        self.assertEqual((result.failed, result.attempted), (1, 5))
        result = doctest.testmod(pin, optionflags=doctest.IGNORE_EXCEPTION_DETAIL)
        self.assertEqual((result.failed, result.attempted), (0, 5))
        result = doctest.testmod(pin, optionflags=doctest.ELLIPSIS)
        self.assertEqual((result.failed, result.attempted), (1, 5))
        # compact / clean / format values.
        for value, wanted in [('3100 6004 4563 5', '3100600445635'), (' 3100600445635 ', '3100600445635'), ('3100600445635\t', '3100600445635'), ('3-1006-00445-63-5', '3100600445635'), ('31006004456.5', '31006004456.5'), ('31006004456:5', '31006004456:5'), ('31006004456_5', '31006004456_5'), ('3100600445635\u2014', '3100600445635'), ('3100600445635\u2013', '3100600445635'), ('3100600445635\u00a0', '3100600445635'), ('3100600445635\u200b', '3100600445635\u200b'), ('3100\t600445635', '3100\t600445635'), (fullwidth, '3100600445635'), (arabic, arabic), (['3100600445635'], '3100600445635'), ({'x': '3100600445635'}, 'x'), ([], '')]:
            with self.subTest(compact=repr(value)):
                self.assertEqual(pin.compact(value), wanted)
        self.assertEqual(pin.clean(' 3100600445635 '), ' 3100600445635 ')
        self.assertEqual(pin.clean('3-1006-00445-63-5'), '3-1006-00445-63-5')
        for value, wanted in [('3100600445635', '3-1006-00445-63-5'), ('3100600445639', '3-1006-00445-63-9'), ('', '----'), ('310060044563', '3-1006-00445-63-'), ('3-1006-00445-63-5', '3-1006-00445-63-5'), (['3100600445635'], '3-1006-00445-63-5')]:
            with self.subTest(format=repr(value)):
                self.assertEqual(pin.format(value), wanted)
        for value in (None, 3100600445635):
            with self.subTest(format=repr(value)):
                with self.assertRaises(InvalidFormat):
                    pin.format(value)
        # calc values and errors.
        for value, wanted in [('310060044563', '5'), ('123456789012', '1'), ('999999999999', '4'), ('000000000000', '1'), ('111111111111', '9'), ('555555555555', '1'), ('610060044563', '0'), ('180000000000', '1'), ('190000000000', '1'), ('', '1'), ('310060044563A', '5'), ('31006004456', '1'), ('31006004456355', '5'), (b'310060044563', '8'), (['310060044563'], '1')]:
            with self.subTest(calc=repr(value)):
                self.assertEqual(pin.calc_check_digit(value), wanted)
        for value, exc in [('31006004456A', ValueError), (None, TypeError), (310060044563, TypeError)]:
            with self.subTest(calc=repr(value)):
                with self.assertRaises(exc):
                    pin.calc_check_digit(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'isdigits', 'format', 'calc_check_digit'):
            with self.subTest(name=name):
                self.assertTrue(hasattr(pin, name))
        for name in ('calc_check_digits', 'checksum', 'info', 'get_bank', 'get_branch', 'get_account', 'get_account_number', 'mask', 'split', 'get_iban', 'to_iban', 'check_kps'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(pin, name))
        from stdnum import util
        self.assertFalse(util.isdigits(fullwidth))
        self.assertFalse(util.isdigits(arabic))
        # A plain import binds nothing; importing th binds pin.
        fresh = subprocess.run([sys.executable, '-c', 'import stdnum; print(hasattr(stdnum, "th"))'], capture_output=True, text=True)
        self.assertEqual(fresh.returncode, 0)
        self.assertEqual(fresh.stdout.strip(), 'False')
        bound = subprocess.run([sys.executable, '-c', 'import stdnum.th; print(sorted(n for n in ("pin", "moa", "vat") if hasattr(stdnum.th, n)))'], capture_output=True, text=True)
        self.assertEqual(bound.returncode, 0)
        self.assertEqual(bound.stdout.strip(), "['moa', 'pin', 'vat']")
        with self.assertRaises(ModuleNotFoundError):
            importlib.import_module('stdnum.th.vat')
        # Full sibling sweep: 337 modules enumerated, 247 leaf
        # modules, 244 of them exposing is_valid (the other three
        # are stdnum.exceptions, stdnum.numdb, stdnum.util).
        import stdnum
        infos = list(pkgutil.walk_packages(stdnum.__path__, 'stdnum.'))
        self.assertEqual(len(infos), 337)
        leaf = 0
        modules = []
        for info in infos:
            try:
                mod = importlib.import_module(info.name)
            except Exception:
                continue
            if not info.ispkg:
                leaf += 1
                if callable(getattr(mod, 'is_valid', None)):
                    modules.append(mod)
        self.assertEqual(leaf, 247)
        self.assertEqual(len(modules), 244)
        expected = [{'co.nit', 'pk.cnic', 'ru.ogrn', 'th.pin', 'th.tin'}, {'jp.cn', 'pk.cnic'}, {'gs1_128', 'jp.cn', 'mk.edb', 'verhoeff'}, {'co.nit', 'damm', 'ean', 'fr.nif', 'gs1_128', 'luhn', 'md.idno', 'mk.edb', 'pt.cc'}, set(), {'ean', 'fi.veronumero', 'iso7064.mod_37_2', 'li.peid'}, {'pk.cnic', 'th.pin', 'th.tin'}, {'damm', 'ean', 'imei', 'imsi', 'meid'}]
        for value, wanted in zip(PROBES, expected):
            found = set()
            for module in modules:
                try:
                    if module.is_valid(value):
                        found.add(module.__name__[7:])
                except Exception:
                    pass
            with self.subTest(probe=value):
                self.assertEqual(found, wanted)

    def test_routes(self):
        for function in ('validate', 'is_valid'):
            for template in ('from stdnum.th.pin import {0}\n{0}(x)', 'from stdnum.th.pin import {0} as v\nv(x)', 'import stdnum.th.pin as p\np.{0}(x)', 'import stdnum.th.pin\nstdnum.th.pin.{0}(x)', 'from stdnum.th import pin\npin.{0}(x)', 'import stdnum.th\nstdnum.th.pin.{0}(x)', 'import stdnum.th\nth.pin.{0}(x)', 'import stdnum\nstdnum.th.pin.{0}(x)', 'import stdnum.th as th\nth.pin.{0}(x)', 'from stdnum import th\nth.pin.{0}(x)'):
                with self.subTest(route=template, function=function):
                    self.assertTrue(evidence(template.format(function)))
        for name in GENERIC_NAMES:
            with self.subTest(name=name):
                self.assertTrue(evidence('obj.' + name + '(x)'))
                self.assertTrue(evidence('from foo import ' + name + '\n' + name + '(x)'))
        for source in ('validate(x)', 'is_valid(x)', 'unknown.validate(x)', 'obj.validate(x)', 'obj.is_valid(x)', 'import pin\npin.validate(x)', 'import pin\npin.is_valid(x)', 'from stdnum.th.pin import validate\ndef validate(x): pass\nvalidate(x)', 'from stdnum.th.pin import validate\nvalidate = lambda x: x\nvalidate(x)', 'import stdnum.th.pin as p\np = other\np.validate(x)', 'from stdnum.th.pin import validate\n', 'import re\nre.match("3100600445635", x)', '"validate pin"', '# validate pin\nx = 1', 'import subprocess\nsubprocess.run(["check", x])', 'def broken(:\n'):
            with self.subTest(source=source):
                self.assertFalse(evidence(source))
        for source, wanted in ((HAND_TRUE_WEIGHTS, True), (HAND_TRUE_FORMULA, True), (HAND_TRUE_DICT, True), (HAND_TRUE_IFEXP, True), (HAND_FALSE_LUHN, False), (HAND_FALSE_DAMM, False), (HAND_FALSE_REGEX, False), (HAND_FALSE_NO_COMPONENT, False), (HAND_FALSE_NO_REMAINDER, False), (HAND_FALSE_FRONT_CHECK, False)):
            with self.subTest(hand_rolled=source.splitlines()[2][:40] if len(source.splitlines()) > 2 else source[:40]):
                self.assertEqual(evidence(source), wanted)

    def test_not_evidence(self):
        for name in ('compact', 'clean', 'isdigits', 'format', 'calc_check_digit', 'checksum', 'info', 'get_bank', 'get_branch', 'get_account', 'to_iban'):
            with self.subTest(name=name):
                self.assertFalse(evidence('from stdnum.th import pin\npin.' + name + '(x)'))
        modules = ['luhn', 'damm', 'verhoeff', 'gs1_128', 'iso7064.mod_37_36', 'iso7064.mod_11_2', 'iso7064.mod_11_10', 'iso7064.mod_37_2', 'li.peid', 'fi.veronumero', 'de.stnr', 'kr.brn', 'gb.nhs', 'gb.vat', 'gb.utr', 'sg.uen', 'us.rtn', 'ch.esr', 'pt.cc', 'th.tin', 'th.moa', 'co.nit', 'pk.cnic', 'ru.ogrn', 'jp.cn', 'mk.edb', 'fr.nif', 'md.idno', 'ean', 'imei', 'imsi', 'meid', 'ar.cbu', 'ar.cuit', 'ar.dni', 'us.ssn', 'fr.nir', 'fr.siren', 'fr.siret', 'be.nn', 'es.ccc', 'es.iban', 'iban', 'ca.sin', 'fi.hetu', 'de.idnr', 'hr.oib', 'dk.cvr', 'ua.edrpou', 'in_.aadhaar', 'pl.pesel', 'es.dni', 'nl.bsn', 'isni', 'isin', 'cn.ric']
        for module in modules:
            for function in ('validate', 'is_valid'):
                with self.subTest(module=module, function=function):
                    self.assertFalse(evidence('import stdnum.' + module + '\nstdnum.' + module + '.' + function + '(x)'))
        for module in ('validators', 'idutils', 'pin'):
            for name in ('card_number', 'card', 'isin', 'iban', 'visa', 'mastercard', 'amex', 'email', 'url', 'is_pmid', 'is_gnd', 'is_viaf', 'is_handle', 'is_rfc3987_iri', 'is_email', 'is_url', 'is_urn', 'is_lsid', 'validate', 'is_valid'):
                with self.subTest(module=module, name=name):
                    self.assertFalse(evidence('import ' + module + '\n' + module + '.' + name + '(x)'))
        for source in ('import re\nre.match("3100600445635", x)', '"validate pin"', '# validate pin\nx = 1', 'import subprocess\nsubprocess.run(["check", x])', 'def broken(:\n', 'from stdnum.th.pin import validate\n'):
            with self.subTest(source=source):
                self.assertFalse(evidence(source))
        try:
            from stdnum.th import pin, tin
            from stdnum.exceptions import InvalidComponent
        except ImportError:
            self.skipTest('python-stdnum is not installed')
        try:
            import validators
            from validators import ValidationError
            import idutils
        except ImportError:
            return
        # Bare algorithm and barcode modules judge their own rule.
        from stdnum import luhn, damm, verhoeff
        for module, wanted in ((luhn, {'0000000000000'}), (damm, {'0000000000000', '31006004456355'}), (verhoeff, {'9999999999999'})):
            for probe in PROBES:
                with self.subTest(module=module.__name__, probe=probe):
                    self.assertIs(module.is_valid(probe), probe in wanted)
        # Per-module acceptor sets over the eight probes.
        for modname, wanted in sorted(EXPECTED_ACCEPTORS.items()):
            got = {probe for probe in PROBES if accepts(modname, probe)}
            with self.subTest(module=modname):
                self.assertEqual(got, wanted)
        # The Thai TIN false friend: accepts both passing PIN probes
        # plus a memorandum number that fails PIN on component.
        self.assertTrue(tin.is_valid('0994000617721'))
        self.assertFalse(pin.is_valid('0994000617721'))
        with self.assertRaises(InvalidComponent):
            pin.validate('0994000617721')
        self.assertEqual(tin.tin_type('3100600445635'), 'pin')
        self.assertEqual(tin.tin_type('0994000617721'), 'moa')
        # No bare-pin route: the bare package exists on PyPI as
        # Pinocchio but ships no importable pin module here.
        with self.assertRaises(ModuleNotFoundError):
            importlib.import_module('pin')
        # Modules the R360 spec wrongly asserted as existing.
        for modname in ('stdnum.ar.personalid', 'stdnum.ar.vat', 'stdnum.th.iban'):
            with self.subTest(module=modname):
                with self.assertRaises(ModuleNotFoundError):
                    importlib.import_module(modname)
        # IBAN: Thailand has no IBAN; a PIN pass implies nothing.
        from stdnum import iban as std_iban
        from stdnum.es import iban as es_iban
        from stdnum.exceptions import InvalidComponent as IbanComponent
        for probe in PROBES:
            with self.subTest(probe=probe):
                self.assertFalse(std_iban.is_valid(probe))
                self.assertFalse(es_iban.is_valid(probe))
        with self.assertRaises(IbanComponent):
            std_iban.validate('TH921234567890123456789012')
        self.assertTrue(std_iban.is_valid('GB82WEST12345698765432'))
        with self.assertRaises(IbanComponent):
            es_iban.validate('GB82WEST12345698765432')
        self.assertFalse(pin.is_valid('2850590940090418135201'))
        # validators: no PIN predicate; isin returns an instance.
        for name in ('pin', 'is_pin', 'th_pin', 'is_th_pin', 'th', 'is_th', 'thai_pin', 'is_thai_pin', 'thai', 'is_thai', 'personal_identification_number', 'is_personal_identification_number', 'pin_number', 'is_pin_number'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(validators, name))
        for probe in PROBES:
            with self.subTest(probe=probe):
                for name in ('isin', 'iban', 'visa', 'mastercard', 'amex', 'email', 'url'):
                    self.assertIsInstance(getattr(validators, name)(probe), ValidationError)
                result = validators.card_number(probe)
                if probe == '0000000000000':
                    self.assertIs(result, True)
                else:
                    self.assertIsInstance(result, ValidationError)
        with self.assertRaises(TypeError):
            validators.card(PROBES[0])
        # idutils truth table.
        self.assertNotIn('pin', idutils.IDUTILS_PID_SCHEMES)
        for probe in PROBES:
            with self.subTest(probe=probe):
                if probe == '310060044563A':
                    self.assertIsNone(idutils.is_pmid(probe))
                else:
                    self.assertIsNotNone(idutils.is_pmid(probe))
                if probe in ('9999999999999', '0000000000000'):
                    self.assertIsNone(idutils.is_gnd(probe))
                else:
                    self.assertIsNotNone(idutils.is_gnd(probe))
                self.assertFalse(idutils.is_viaf(probe))
                self.assertFalse(idutils.is_isbn10(probe))
                self.assertFalse(idutils.is_isbn13(probe))
                self.assertFalse(idutils.is_issn(probe))
                self.assertFalse(idutils.is_orcid(probe))
                self.assertIsNone(idutils.is_doi(probe))
                self.assertEqual(idutils.normalize_pid(probe, 'pin'), probe)
                self.assertEqual(idutils.to_url(probe, 'pin'), '')
                if probe == '0000000000000':
                    self.assertTrue(idutils.is_ean13(probe))
                else:
                    self.assertFalse(idutils.is_ean13(probe))
                for name in ('is_handle', 'is_rfc3987_iri', 'is_email', 'is_url', 'is_urn', 'is_lsid'):
                    self.assertFalse(getattr(idutils, name)(probe))
        self.assertEqual([idutils.detect_identifier_schemes(probe) for probe in PROBES], [['gnd', 'pmid'], ['gnd', 'pmid'], ['pmid'], ['ean13'], ['gnd'], ['gnd', 'pmid'], ['gnd', 'pmid'], ['gnd', 'pmid']])

    def test_cli(self):
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'th_pin_validation_claim_audit'] + list(args), cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / 'README.md').write_text('pin validation')
            out = run('audit', tmp, '--json')
            self.assertEqual(out.returncode, 2)
            self.assertEqual(json.loads(out.stdout)['findings'][0]['id'], 'documented-pin-validation-claim-false')
            self.assertEqual(json.loads(out.stdout)['findings'][0]['severity'], 'HIGH')
            (path / 'README.md').write_text('no pin validation')
            (path / 'app.py').write_text('from stdnum.th.pin import validate\nvalidate(x)')
            out = run('audit', tmp, '--json')
            self.assertEqual(out.returncode, 2)
            self.assertEqual(json.loads(out.stdout)['findings'][0]['id'], 'documented-no-pin-validation-claim-false')
            self.assertEqual(json.loads(out.stdout)['findings'][0]['severity'], 'HIGH')
            (path / 'app.py').unlink()
            self.assertEqual(run('audit', tmp).returncode, 0)
            (path / 'README.md').write_text('documented pin validation claim false')
            out = run('audit', tmp, '--json')
            self.assertEqual(out.returncode, 2)
            self.assertEqual(json.loads(out.stdout)['findings'][0]['id'], 'documented-pin-validation-claim-false')
            (path / 'README.md').write_text('pin validation claim audit')
            out = run('audit', tmp, '--json')
            self.assertEqual(out.returncode, 2)
            self.assertEqual(json.loads(out.stdout)['findings'][0]['id'], 'documented-pin-validation-claim-false')
            (path / 'README.md').write_text('documented no pin validation claim false')
            (path / 'app.py').write_text('from stdnum.th.pin import validate\nvalidate(x)')
            out = run('audit', tmp, '--json')
            self.assertEqual(out.returncode, 2)
            self.assertEqual(json.loads(out.stdout)['findings'][0]['id'], 'documented-no-pin-validation-claim-false')
            (path / 'app.py').unlink()
            self.assertEqual(run('audit', tmp).returncode, 0)
            for text, expected in [('documented pin validation claim false', (True, False)), ('pin validation claim audit', (True, False)), ('documented no pin validation claim false', (False, True))]:
                with self.subTest(text=text):
                    self.assertEqual(claims(text), expected)
                    (path / 'README.md').write_text(text)
                    if expected[1]:
                        (path / 'app.py').write_text('from stdnum.th.pin import validate\nvalidate(x)')
                    else:
                        if (path / 'app.py').exists():
                            (path / 'app.py').unlink()
                    result = json.loads(run('audit', tmp, '--json').stdout)
                    self.assertEqual(result['findings'][0]['id'], 'documented-no-pin-validation-claim-false' if expected[1] else 'documented-pin-validation-claim-false')
            (path / 'README.md').write_text('pin validation')
            if (path / 'app.py').exists():
                (path / 'app.py').unlink()
            (path / 'tests').mkdir()
            (path / 'tests' / 'test_app.py').write_text('from stdnum.th.pin import validate\nvalidate(x)\n')
            result = json.loads(run('audit', tmp, '--json').stdout)
            self.assertEqual(run('audit', tmp).returncode, 0)
            self.assertEqual(result['findings'][0]['severity'], 'MEDIUM')
            self.assertEqual(run('audit', tmp, '--fail-on', 'medium').returncode, 2)
            (path / 'tests' / 'test_app.py').unlink()
            (path / 'tests').rmdir()
            (path / 'a.py').write_text('from stdnum.th.pin import validate\n')
            (path / 'b.py').write_text('validate(x)\n')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'], 'documented-pin-validation-claim-false')
            (path / 'a.py').unlink()
            (path / 'b.py').unlink()
            (path / 'docs').mkdir()
            (path / 'docs' / 'guide.md').write_text('pin validation')
            (path / 'README.md').write_text('plain text')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            self.assertEqual(run('audit', tmp, '--ignore', 'docs').returncode, 0)
            self.assertEqual(run('audit', tmp, '--ignore', 'docs', '--ignore', 'README.md').returncode, 0)
            bad = subprocess.run([sys.executable, '-m', 'th_pin_validation_claim_audit', 'audit', str(path / 'missing'), '--json'], cwd=str(ROOT), capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1)
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        for paragraph in re.split(r'\n\s*\n', prose(readme)):
            with self.subTest(paragraph=paragraph[:40]):
                self.assertEqual(claims(paragraph), (False, False))
        prose_text = prose(readme)
        self.assertNotIn('th-pin-validation-claim-audit', prose_text)
        self.assertNotIn('documented-pin-validation-claim-false', prose_text)
        self.assertNotIn('documented-no-pin-validation-claim-false', prose_text)
        self.assertNotIn('the phrase', readme.lower())
        self.assertNotIn('a tool that', readme.lower())
        for sentence in REQUIRED_SENTENCES:
            with self.subTest(sentence=sentence[:40]):
                self.assertIn(sentence, prose_text)
        start = readme.index('## Differentiation')
        lines = readme[start:].splitlines()
        open_idx = lines.index('```text')
        close_idx = lines.index('```', open_idx + 1)
        neighbours = lines[open_idx + 1:close_idx]
        self.assertEqual(len(neighbours), 204)
        self.assertEqual(len(set(neighbours)), 204)
        for line in neighbours:
            with self.subTest(line=line[:40]):
                self.assertIn('(the ', line)
        section = readme[readme.index('## Matching limitations'):readme.index('## Differentiation')]
        lines = section.splitlines()
        paired = 0
        index = 0
        while index < len(lines):
            if lines[index].strip() == '```text':
                close = index + 1
                while lines[close].strip() != '```':
                    close += 1
                following = close + 1
                while following < len(lines) and not lines[following].strip():
                    following += 1
                if following < len(lines) and (lines[following].startswith('In tool docs it almost always') or lines[following].startswith('It almost always names') or lines[following].startswith('The bare term "')):
                    paired += 1
                index = close + 1
            else:
                index += 1
        self.assertEqual(paired, 29)
        for wording in ('validate pin', 'pin validation', 'pin validator', 'pin check', 'check pin', 'verify pin', 'pin verification', 'validate pin format', 'pin format validation', 'valid pin', 'pin is valid', 'pin is invalid', 'pin validity', 'pin checker', 'validate pin number', 'pin number validation', 'pin number validator', 'validate th pin', 'th pin validation', 'pin code validation'):
            with self.subTest(wording=wording):
                self.assertIn('```text\n' + wording + '\n```', readme)
        for term in ('pin', 'PIN', 'thai personal identification number', 'PIN number', 'personal identification number', 'check digit', 'Ministry of Interior', 'mod 11', 'personal number'):
            with self.subTest(term=term):
                self.assertIn('```text\n' + term + '\n```', readme)


if __name__ == '__main__':
    unittest.main()
