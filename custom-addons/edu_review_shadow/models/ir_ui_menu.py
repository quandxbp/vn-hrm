from odoo import api, models


class IrUiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    @api.model
    def _visible_menu_ids(self, debug=False):
        visible = super()._visible_menu_ids(debug=debug)
        if debug:
            return visible
        debug_menus = (
            self.env.ref(xmlid, raise_if_not_found=False)
            for xmlid in ('edu_review_shadow.menu_shadow', 'edu_review_shadow.menu_review_highlight')
        )
        return visible.difference(menu.id for menu in debug_menus if menu)
