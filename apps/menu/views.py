from collections import defaultdict

from rest_framework import viewsets

from .models import MenuItem
from .serializers import MenuItemSerializer


class MenuItemViewSet(viewsets.ReadOnlyModelViewSet):
    # Only top-level items are listed; each one's full subtree comes along via
    # the serializer's recursive `children`.
    queryset = MenuItem.objects.filter(parent__isnull=True)
    serializer_class = MenuItemSerializer
    # A nav tree has no "next page" — paginating it would be meaningless and
    # would wrap the response in {count, next, previous, results} for no reason.
    pagination_class = None

    def get_serializer_context(self):
        context = super().get_serializer_context()
        # The whole tree in ONE query, grouped by parent: a prefetch of fixed depth left one query per node
        # below that depth (the live menu is 4-5 levels deep: 293 queries). Rows keep the model's order (order, id).
        children_of = defaultdict(list)
        for item in MenuItem.objects.filter(parent__isnull=False):
            children_of[item.parent_id].append(item)
        context["children_of"] = children_of
        return context
