def get_bool_from_args(args, arg_name, default_value):
    if arg_name in args:
        arg_val = args[arg_name].lower()
        parsed = arg_val in ('true', 't', 'on', 'yes', '1')
        print(f'Got {arg_name} from args: \"{arg_val}\" Parsed:{parsed}')
        return parsed

    print(f'Arg {arg_name} not found in args, using default {default_value}')
    return default_value