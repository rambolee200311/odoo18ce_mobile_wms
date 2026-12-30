import json
import math
from datetime import date, datetime

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class PdaRuntimeAction(models.Model):
    _name = "pda.runtime.action"
    _description = "PDA Runtime Business Action"
    _order = "name, id"

    name = fields.Char(required=True)
    key = fields.Char(required=True, index=True)
    model_name = fields.Char(required=True, index=True)
    method_name = fields.Char(required=True)
    call_mode = fields.Selection(
        [("model", "Model method"), ("record", "Record method")],
        default="model",
        required=True,
    )
    access_mode = fields.Selection(
        [("read", "Read"), ("create", "Create"), ("write", "Write"), ("unlink", "Unlink"), ("none", "Method-managed")],
        default="read",
        required=True,
    )
    allowed_group_ids = fields.Many2many("res.groups", required=True)
    argument_schema = fields.Json(
        default=lambda self: {"args": [], "kwargs": {"allowed": [], "required": []}},
        required=True,
        help="TV-01 bounded schema: positional arg types and allowed/required keyword names.",
    )
    max_record_ids = fields.Integer(default=20)
    max_results = fields.Integer(default=50)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("pda_runtime_action_key_unique", "unique(key)", "Action keys must be unique."),
    ]

    @api.constrains("key", "model_name", "method_name", "max_record_ids", "max_results", "argument_schema")
    def _check_registration(self):
        for action in self:
            if not action.key or not action.key.replace("_", "").replace(".", "").isalnum():
                raise ValidationError(_("Action keys may contain only letters, numbers, dots and underscores."))
            if action.model_name not in self.env.registry.models:
                raise ValidationError(_("The registered model is not available: %s") % action.model_name)
            if not action.method_name or action.method_name.startswith("_"):
                raise ValidationError(_("Only public model methods can be registered."))
            target = getattr(self.env[action.model_name], action.method_name, None)
            if not callable(target):
                raise ValidationError(_("The registered method does not exist: %s.%s") % (action.model_name, action.method_name))
            if action.max_record_ids < 0 or action.max_record_ids > 100:
                raise ValidationError(_("The record ID limit must be between 0 and 100."))
            if action.max_results < 1 or action.max_results > 500:
                raise ValidationError(_("The result limit must be between 1 and 500."))
            if not isinstance(action.argument_schema, dict):
                raise ValidationError(_("The argument schema must be an object."))
            if not isinstance(action.argument_schema.get("args", []), list):
                raise ValidationError(_("The positional argument schema must be a list."))
            kwargs_schema = action.argument_schema.get("kwargs", {})
            if not isinstance(kwargs_schema, dict):
                raise ValidationError(_("The keyword argument schema must be an object."))
            if not isinstance(kwargs_schema.get("allowed", []), list) or not isinstance(kwargs_schema.get("required", []), list):
                raise ValidationError(_("Allowed and required keyword arguments must be lists."))
            if not set(kwargs_schema.get("required", [])) <= set(kwargs_schema.get("allowed", [])):
                raise ValidationError(_("Required keyword arguments must also be allowed."))


class PdaRuntimeExecutor(models.AbstractModel):
    _name = "pda.runtime.executor"
    _description = "PDA Runtime Registered Action Executor"

    @api.model
    def execute_action(self, key, args=None, kwargs=None, record_ids=None):
        """Execute one method explicitly registered by a system administrator.

        The caller may choose values, but cannot choose a model or method. The
        registry row supplies both, constrains call shape, access level, groups,
        record scope, and result limits.
        """
        if not isinstance(key, str) or not key or len(key) > 120:
            raise ValidationError(_("A registered action key is required."))
        args = args if args is not None else []
        kwargs = kwargs if kwargs is not None else {}
        record_ids = record_ids if record_ids is not None else []
        if not isinstance(args, list) or not isinstance(kwargs, dict) or not isinstance(record_ids, list):
            raise ValidationError(_("Action arguments, keyword arguments and record IDs have invalid types."))
        if len(args) > 20 or len(kwargs) > 30 or len(record_ids) > 100:
            raise ValidationError(_("The action request exceeds the runtime limits."))
        if any(type(record_id) is not int or record_id <= 0 for record_id in record_ids):
            raise ValidationError(_("Record IDs must be positive integers."))

        action = self.env["pda.runtime.action"].sudo().search(
            [("key", "=", key), ("active", "=", True)], limit=1
        )
        if not action:
            raise AccessError(_("This PDA business action is not registered or is inactive."))
        if not self._is_allowed_group(action):
            raise AccessError(_("You are not allowed to run this PDA business action."))
        self._validate_arguments(action, args, kwargs)

        model = self.env[action.model_name]
        self._check_model_access(model, action.access_mode)
        if action.call_mode == "record":
            if not record_ids or len(record_ids) > action.max_record_ids:
                raise ValidationError(_("This action requires a permitted set of record IDs."))
            records = model.browse(record_ids).exists()
            if len(records) != len(record_ids):
                raise UserError(_("One or more records no longer exist."))
            records.check_access(action.access_mode if action.access_mode != "none" else "read")
            target = getattr(records, action.method_name)
        else:
            if record_ids:
                raise ValidationError(_("Record IDs are not accepted by this model-level action."))
            target = getattr(model, action.method_name)

        self._cap_read_limit(action, args, kwargs)
        result = target(*args, **kwargs)
        safe_result = self._json_safe(result, action.max_results)
        try:
            encoded_result = json.dumps(safe_result, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as error:
            raise UserError(_("The registered action returned a non-JSON value.")) from error
        if len(encoded_result) > 1024 * 1024:
            raise UserError(_("The registered action response exceeds the 1 MB runtime limit."))
        return {
            "action_key": action.key,
            "result": safe_result,
        }

    def _is_allowed_group(self, action):
        data = self.env["ir.model.data"].sudo()
        allowed_xmlids = data.search_read(
            [("model", "=", "res.groups"), ("res_id", "in", action.allowed_group_ids.ids)],
            ["module", "name", "res_id"],
        )
        allowed_ids = {row["res_id"] for row in allowed_xmlids if self.env.user.has_group("%s.%s" % (row["module"], row["name"]))}
        return bool(allowed_ids.intersection(action.allowed_group_ids.ids))

    @staticmethod
    def _check_model_access(model, access_mode):
        if access_mode != "none":
            model.check_access(access_mode)

    def _validate_arguments(self, action, args, kwargs):
        schema = action.argument_schema or {}
        arg_schemas = schema.get("args", [])
        min_args = schema.get("min_args", len(arg_schemas))
        max_args = schema.get("max_args", len(arg_schemas))
        if len(args) < min_args or len(args) > max_args:
            raise ValidationError(_("This action received an invalid number of positional arguments."))
        for index, value in enumerate(args):
            if index < len(arg_schemas):
                self._validate_value(value, arg_schemas[index], "args[%s]" % index)
            else:
                self._validate_value(value, {"type": "any"}, "args[%s]" % index)
        kwargs_schema = schema.get("kwargs", {})
        allowed = set(kwargs_schema.get("allowed", []))
        required = set(kwargs_schema.get("required", []))
        if set(kwargs) - allowed:
            raise ValidationError(_("This action received an unregistered keyword argument."))
        if required - set(kwargs):
            raise ValidationError(_("This action is missing a required keyword argument."))
        types = kwargs_schema.get("types", {})
        for name, value in kwargs.items():
            self._validate_value(value, types.get(name, {"type": "any"}), "kwargs.%s" % name)
        self._validate_json_size({"args": args, "kwargs": kwargs})

    def _validate_value(self, value, schema, path):
        schema = schema or {"type": "any"}
        expected = schema.get("type", "any")
        type_checks = {
            "string": lambda item: isinstance(item, str),
            "integer": lambda item: type(item) is int,
            "number": lambda item: type(item) in (int, float) and math.isfinite(item),
            "boolean": lambda item: type(item) is bool,
            "array": lambda item: isinstance(item, list),
            "object": lambda item: isinstance(item, dict),
            "any": lambda item: True,
        }
        if expected not in type_checks or not type_checks[expected](value):
            raise ValidationError(_("Invalid value type at %s.") % path)
        if "max_length" in schema and isinstance(value, (str, list, dict)) and len(value) > schema["max_length"]:
            raise ValidationError(_("Value at %s is too long." ) % path)
        if "min" in schema and type(value) in (int, float) and value < schema["min"]:
            raise ValidationError(_("Value at %s is below the minimum." ) % path)
        if "max" in schema and type(value) in (int, float) and value > schema["max"]:
            raise ValidationError(_("Value at %s is above the maximum." ) % path)
        if "enum" in schema and value not in schema["enum"]:
            raise ValidationError(_("Value at %s is not allowed." ) % path)
        if expected == "array":
            item_schema = schema.get("items", {"type": "any"})
            for index, item in enumerate(value):
                self._validate_value(item, item_schema, "%s[%s]" % (path, index))
        if expected == "object":
            properties = schema.get("properties", {})
            if schema.get("additional_properties", False) is False and set(value) - set(properties):
                raise ValidationError(_("Unregistered object property at %s.") % path)
            for name, item in value.items():
                self._validate_value(item, properties.get(name, {"type": "any"}), "%s.%s" % (path, name))

    def _validate_json_size(self, value, depth=0):
        if depth > 8:
            raise ValidationError(_("Action arguments are nested too deeply."))
        if isinstance(value, dict):
            if len(value) > 100:
                raise ValidationError(_("Action argument object is too large."))
            for item in value.values():
                self._validate_json_size(item, depth + 1)
        elif isinstance(value, list):
            if len(value) > 100:
                raise ValidationError(_("Action argument list is too large."))
            for item in value:
                self._validate_json_size(item, depth + 1)
        elif isinstance(value, str) and len(value) > 4096:
            raise ValidationError(_("Action argument text is too long."))
        elif value is not None and type(value) not in (str, int, float, bool):
            raise ValidationError(_("Action arguments must contain JSON values only."))

    @staticmethod
    def _cap_read_limit(action, args, kwargs):
        if action.method_name != "search_read":
            return
        if "limit" in kwargs:
            kwargs["limit"] = min(max(int(kwargs["limit"] or action.max_results), 1), action.max_results)
        elif len(args) < 3:
            kwargs["limit"] = action.max_results
        elif args[2] is None or args[2] > action.max_results:
            args[2] = action.max_results

    def _json_safe(self, value, max_items, depth=0):
        if depth > 12:
            raise UserError(_("The registered action returned data nested too deeply."))
        if isinstance(value, models.BaseModel):
            if len(value) > max_items:
                raise UserError(_("The registered action returned too many records."))
            return [self._json_safe(row, max_items, depth + 1) for row in value.read()] if value else []
        if isinstance(value, dict):
            if len(value) > 100:
                raise UserError(_("The registered action returned an oversized object."))
            return {str(key): self._json_safe(item, max_items, depth + 1) for key, item in value.items()}
        if isinstance(value, (list, tuple, set)):
            if len(value) > max_items:
                raise UserError(_("The registered action returned too many items."))
            return [self._json_safe(item, max_items, depth + 1) for item in value]
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if value is None or type(value) in (str, int, float, bool):
            if type(value) is float and not math.isfinite(value):
                raise UserError(_("The registered action returned a non-finite number."))
            if isinstance(value, str) and len(value) > 65536:
                raise UserError(_("The registered action returned an oversized text value."))
            return value
        try:
            json.dumps(value)
            return value
        except (TypeError, ValueError) as error:
            raise UserError(_("The registered action returned a non-JSON value.")) from error
