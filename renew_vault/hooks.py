app_name = "renew_vault"
app_title = "Renew Vault"
app_publisher = "Joshy Sunny"
app_description = "An app to manage renewals expiry tracking of services, contracts, subscriptions etc"
app_email = "jkonoor.official@gmail.com"
app_license = "agpl-3.0"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "renew_vault",
# 		"logo": "/assets/renew_vault/logo.png",
# 		"title": "Renew Vault",
# 		"route": "/renew_vault",
# 		"has_permission": "renew_vault.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/renew_vault/css/renew_vault.css"
# app_include_js = "/assets/renew_vault/js/renew_vault.js"

# include js, css files in header of web template
# web_include_css = "/assets/renew_vault/css/renew_vault.css"
# web_include_js = "/assets/renew_vault/js/renew_vault.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "renew_vault/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "renew_vault/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "renew_vault.utils.jinja_methods",
# 	"filters": "renew_vault.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "renew_vault.install.before_install"
# after_install = "renew_vault.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "renew_vault.uninstall.before_uninstall"
# after_uninstall = "renew_vault.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "renew_vault.utils.before_app_install"
# after_app_install = "renew_vault.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "renew_vault.utils.before_app_uninstall"
# after_app_uninstall = "renew_vault.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "renew_vault.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "renew_vault.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"renew_vault.tasks.all"
# 	],
# 	"daily": [
# 		"renew_vault.tasks.daily"
# 	],
# 	"hourly": [
# 		"renew_vault.tasks.hourly"
# 	],
# 	"weekly": [
# 		"renew_vault.tasks.weekly"
# 	],
# 	"monthly": [
# 		"renew_vault.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "renew_vault.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "renew_vault.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "renew_vault.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "renew_vault.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["renew_vault.utils.before_request"]
# after_request = ["renew_vault.utils.after_request"]

# Job Events
# ----------
# before_job = ["renew_vault.utils.before_job"]
# after_job = ["renew_vault.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"renew_vault.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


# Website
# -------
website_route_rules = [
	{"from_route": "/renew_vault/<path:app_path>", "to_route": "renew_vault"},
]
