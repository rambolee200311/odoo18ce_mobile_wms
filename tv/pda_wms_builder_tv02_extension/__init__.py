from . import models


def post_init_hook(env):
    env["pda.tv02.count.ticket"].sudo().initialize_demo()
