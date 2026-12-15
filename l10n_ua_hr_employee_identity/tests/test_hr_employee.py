from datetime import date

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import new_test_user
from odoo.tests.common import TransactionCase

from ..models.hr_employee import check_rnokpp

PRIVATE_FIELDS = [
    "l10n_ua_rnokpp",
    "l10n_ua_rnokpp_refused",
    "l10n_ua_passport_series",
    "l10n_ua_passport_number",
    "l10n_ua_eddr_number",
    "l10n_ua_disability_group",
    "l10n_ua_disability_certificate",
    "l10n_ua_disability_expiry_date",
]


class TestL10nUaHrEmployee(TransactionCase):
    """Tests for the l10n.ua.hr.employee module."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Employee = cls.env["hr.employee"]
        # Ukraine country
        cls.ua_country = cls.env.ref("base.ua")
        # A Ukrainian company for context
        cls.ua_company = cls.env["res.company"].create(
            {
                "name": "UA Test Company",
                "country_id": cls.ua_country.id,
            }
        )
        # Users for the access tests
        cls.user_internal = new_test_user(
            cls.env,
            login="l10n_ua_internal",
            groups="base.group_user",
        )
        cls.user_hr = new_test_user(
            cls.env,
            login="l10n_ua_hr_officer",
            groups="hr.group_hr_user",
        )
        # Employee in the default company, so that only field groups
        # (not multi-company rules) decide the access tests
        cls.employee_private = cls.Employee.create(
            {
                "name": "Olena Shevchenko",
                "l10n_ua_rnokpp": "1234567899",
            }
        )

    # ---- check_rnokpp function tests -------------------------------

    def test_01_check_rnokpp_valid(self):
        """A properly-formed RNOKPP passes the check-digit test."""
        self.assertTrue(check_rnokpp("1234567899"))

    def test_02_check_rnokpp_invalid_check_digit(self):
        """A wrong check digit fails."""
        self.assertFalse(check_rnokpp("1234567890"))

    def test_03_check_rnokpp_wrong_length(self):
        """Anything shorter or longer than 10 digits is invalid."""
        self.assertFalse(check_rnokpp("12345"))
        self.assertFalse(check_rnokpp("12345678901"))

    def test_04_check_rnokpp_non_digits(self):
        """Non-numeric values fail."""
        self.assertFalse(check_rnokpp("abcdefghij"))
        self.assertFalse(check_rnokpp("12345 6789"))

    def test_05_check_rnokpp_empty(self):
        """Empty / None values return False."""
        self.assertFalse(check_rnokpp(""))
        self.assertFalse(check_rnokpp(None))

    # ---- Model constraint tests ------------------------------------

    def test_06_create_employee_with_valid_rnokpp(self):
        """An employee can be created with a valid RNOKPP."""
        emp = self.Employee.create(
            {
                "name": "Ivan Petrenko",
                "company_id": self.ua_company.id,
                "l10n_ua_rnokpp": "1234567899",
            }
        )
        self.assertEqual(emp.l10n_ua_rnokpp, "1234567899")

    def test_07_create_employee_with_invalid_rnokpp_raises(self):
        """Invalid RNOKPP raises ValidationError."""
        with self.assertRaises(ValidationError):
            self.Employee.create(
                {
                    "name": "Ivan Petrenko",
                    "company_id": self.ua_company.id,
                    "l10n_ua_rnokpp": "1234567890",  # wrong check digit
                }
            )

    def test_08_refused_with_rnokpp_raises(self):
        """Cannot have both refused=True and a filled RNOKPP."""
        with self.assertRaises(ValidationError):
            self.Employee.create(
                {
                    "name": "Ivan Petrenko",
                    "company_id": self.ua_company.id,
                    "l10n_ua_rnokpp": "1234567899",
                    "l10n_ua_rnokpp_refused": True,
                }
            )

    def test_09_refused_without_rnokpp_ok(self):
        """Refused=True with empty RNOKPP is valid."""
        emp = self.Employee.create(
            {
                "name": "Ivan Petrenko",
                "company_id": self.ua_company.id,
                "l10n_ua_rnokpp_refused": True,
                "l10n_ua_passport_series": "ЕА",
                "l10n_ua_passport_number": "338960",
            }
        )
        self.assertTrue(emp.l10n_ua_rnokpp_refused)
        self.assertFalse(emp.l10n_ua_rnokpp)

    def test_10_passport_series_wrong_format_raises(self):
        """Passport series must be exactly 2 letters."""
        with self.assertRaises(ValidationError):
            self.Employee.create(
                {
                    "name": "Ivan Petrenko",
                    "company_id": self.ua_company.id,
                    "l10n_ua_rnokpp_refused": True,
                    "l10n_ua_passport_series": "ABC",  # 3 letters
                    "l10n_ua_passport_number": "338960",
                }
            )

    def test_11_passport_number_wrong_format_raises(self):
        """Passport number must be exactly 6 digits."""
        with self.assertRaises(ValidationError):
            self.Employee.create(
                {
                    "name": "Ivan Petrenko",
                    "company_id": self.ua_company.id,
                    "l10n_ua_rnokpp_refused": True,
                    "l10n_ua_passport_series": "ЕА",
                    "l10n_ua_passport_number": "3389",  # 4 digits
                }
            )

    def test_12_disability_fields_stored(self):
        """Disability fields are simply stored, no cross-validation."""
        emp = self.Employee.create(
            {
                "name": "Ivan Petrenko",
                "company_id": self.ua_company.id,
                "l10n_ua_disability_group": "group2",
                "l10n_ua_disability_certificate": "МСЕК-12345",
                "l10n_ua_disability_expiry_date": "2027-06-30",
            }
        )
        self.assertEqual(emp.l10n_ua_disability_group, "group2")
        self.assertEqual(emp.l10n_ua_disability_certificate, "МСЕК-12345")

    def test_13_eddr_number_stored(self):
        """EDDR number is stored without validation."""
        emp = self.Employee.create(
            {
                "name": "Ivan Petrenko",
                "company_id": self.ua_company.id,
                "l10n_ua_eddr_number": "20200101-12345",
            }
        )
        self.assertEqual(emp.l10n_ua_eddr_number, "20200101-12345")

    def test_14_check_rnokpp_impossible_date(self):
        """RNOKPP with an out-of-range encoded date fails."""
        # 98765 days = year 2170, impossible
        self.assertFalse(check_rnokpp("9876543215"))

    def test_15_check_rnokpp_wrong_sex(self):
        """RNOKPP encoded sex must match employee sex."""
        # 2249112314 encodes male (9th digit = 1, odd)
        self.assertTrue(check_rnokpp("2249112314", sex="male"))
        self.assertFalse(check_rnokpp("2249112314", sex="female"))
        # Gender "other" or None is not cross-checked
        self.assertTrue(check_rnokpp("2249112314", sex="other"))
        self.assertTrue(check_rnokpp("2249112314", sex=None))

    def test_16_check_rnokpp_birthday_match(self):
        """RNOKPP encoded birthday must match given birthday."""
        # 2249212318 encodes 1961-07-31 male
        self.assertTrue(check_rnokpp("2249212318", birthday=date(1961, 7, 31)))
        self.assertFalse(check_rnokpp("2249212318", birthday=date(1961, 7, 30)))
        # And with matching sex
        self.assertTrue(
            check_rnokpp(
                "2249212318",
                birthday=date(1961, 7, 31),
                sex="male",
            )
        )

    # ---- Access tests: identity data is personal data --------------

    def test_17_private_fields_not_on_public_employee(self):
        """Identity fields must never be exposed on hr.employee.public."""
        public_fields = self.env["hr.employee.public"]._fields
        for fname in PRIVATE_FIELDS:
            with self.subTest(field=fname):
                self.assertNotIn(fname, public_fields)

    def test_18_internal_user_cannot_read_private_fields(self):
        """A user without the HR Officer group cannot read identity fields."""
        employee = self.employee_private.with_user(self.user_internal)
        for fname in PRIVATE_FIELDS:
            with self.subTest(field=fname):
                self.env.invalidate_all()
                with self.assertRaises(AccessError):
                    employee.read([fname])

    def test_19_hr_officer_can_read_private_fields(self):
        """An HR Officer can read identity fields."""
        self.env.invalidate_all()
        employee = self.employee_private.with_user(self.user_hr)
        values = employee.read(PRIVATE_FIELDS)[0]
        self.assertEqual(values["l10n_ua_rnokpp"], "1234567899")
