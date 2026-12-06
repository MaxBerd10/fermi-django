from rest_framework import serializers

from .models import MenuItem


class MenuItemSerializer(serializers.ModelSerializer):
    label = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()

    class Meta:
        model = MenuItem
        fields = ["id", "label", "url", "order", "children"]

    def get_label(self, obj):
        return {"uz": obj.label_uz, "ru": obj.label_ru, "en": obj.label_en}

    def get_children(self, obj):
        # The viewset hands over the whole tree grouped by parent (one query); without it (another caller) ask the database.
        children_of = self.context.get("children_of")
        children = children_of.get(obj.pk, []) if children_of is not None else obj.children.all()
        return MenuItemSerializer(children, many=True, context=self.context).data
