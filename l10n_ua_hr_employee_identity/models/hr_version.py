from odoo import fields, models


class HrVersion(models.Model):
    _inherit = "hr.version"

    # Disability
    l10n_ua_disability_group = fields.Selection(
        selection=[
            ("group1", "Group I"),
            ("group2", "Group II"),
            ("group3", "Group III"),
        ],
        string="Disability Group",
        groups="hr.group_hr_user",
        tracking=True,
        help="Current disability group. Empty means no disability. "
        "History of changes is preserved in the chatter.",
    )
    l10n_ua_disability_certificate = fields.Char(
        string="Disability Certificate",
        groups="hr.group_hr_user",
        tracking=True,
        help="Number of the disability certificate. Required "
        "when the disability group is set.",
    )
    l10n_ua_disability_expiry_date = fields.Date(
        string="Certificate Expiry Date",
        groups="hr.group_hr_user",
        tracking=True,
        help="Date when the disability certificate expires. After this "
        "date the employee must undergo a re-examination by MSEK "
        "to renew the certificate or re-evaluate the disability "
        "group.",
    )
