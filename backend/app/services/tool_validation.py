"""Small JSON-schema subset validator for the finance tool registry."""


def validate_arguments(schema, args):
    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be a JSON object")
    properties = schema.get("properties", {})
    unknown = set(args) - set(properties)
    if unknown and schema.get("additionalProperties") is False:
        raise ValueError(f"Unsupported argument(s): {', '.join(sorted(unknown))}")
    missing = set(schema.get("required", [])) - set(args)
    if missing:
        raise ValueError(f"Missing required argument(s): {', '.join(sorted(missing))}")
    for key, value in args.items():
        spec = properties.get(key, {})
        expected = spec.get("type")
        if expected == "string":
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"'{key}' must be a non-empty string")
            if len(value) > spec.get("maxLength", 1000):
                raise ValueError(f"'{key}' is too long")
        elif expected == "integer":
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"'{key}' must be an integer")
            if value < spec.get("minimum", value) or value > spec.get("maximum", value):
                raise ValueError(f"'{key}' is outside its permitted range")
    return args
