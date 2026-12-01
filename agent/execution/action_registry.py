class ActionRegistry:

    def __init__(self):
        self._actions = {}

    def register(self, action_names, action):

        if isinstance(action_names, str):
            action_names = [action_names]

        for name in action_names:
            self._actions[name.lower()] = action

    def get(self, action_name):

        return self._actions.get(
            action_name.lower()
        )

    def supports(self, action_name):

        return (
            action_name.lower()
            in self._actions
        )