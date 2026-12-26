"""Roteamento de relatórios e categorias (mantém as URLs originais)."""
from flask import Blueprint

from controllers import category_controller as categories
from controllers import report_controller as reports

report_bp = Blueprint('reports', __name__)

report_bp.add_url_rule('/reports/summary', 'summary_report', reports.summary_report, methods=['GET'])
report_bp.add_url_rule('/reports/user/<int:user_id>', 'user_report', reports.user_report, methods=['GET'])

report_bp.add_url_rule('/categories', 'get_categories', categories.list_categories, methods=['GET'])
report_bp.add_url_rule('/categories', 'create_category', categories.create_category, methods=['POST'])
report_bp.add_url_rule('/categories/<int:cat_id>', 'update_category', categories.update_category, methods=['PUT'])
report_bp.add_url_rule('/categories/<int:cat_id>', 'delete_category', categories.delete_category, methods=['DELETE'])
