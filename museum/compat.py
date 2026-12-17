"""Runtime fixes so the pinned Django 5.0 / django-imagekit 5.0 also run on Python 3.14.

Production runs Python 3.11, where neither problem exists, so each fix first checks
that the bug is actually present and does nothing otherwise. Both can be removed once
the project moves to library versions that support Python 3.14.
"""
from copy import copy


def apply():
    _fix_template_context_copy()
    _fix_imagekit_hasher()


def _fix_template_context_copy():
    # Django < 5.2 copies contexts with copy(super()), which Python 3.14 no longer
    # supports. It breaks every admin page (inclusion tags copy the context).
    from django.template import context

    try:
        copy(context.Context())
        return
    except AttributeError:
        pass

    def base_copy(self):
        duplicate = context.BaseContext.__new__(self.__class__)
        duplicate.__dict__ = copy(self.__dict__)
        duplicate.dicts = self.dicts[:]
        return duplicate

    def context_copy(self):
        duplicate = base_copy(self)
        duplicate.render_context = copy(self.render_context)
        return duplicate

    context.BaseContext.__copy__ = base_copy
    context.Context.__copy__ = context_copy


def _fix_imagekit_hasher():
    # imagekit's pickler calls _batch_setitems(items); Python 3.14 added a required
    # second argument (used only in error messages). Saving a building crashes on it.
    from pickle import DICT, MARK

    from imagekit import hashers

    try:
        hashers.pickle({'probe': 1})
        return
    except TypeError:
        pass

    def save_dict(self, obj):
        self.write(MARK + DICT)
        self.memoize(obj)
        self._batch_setitems(sorted(obj.items()), obj)

    hashers.CanonicalizingPickler.save_dict = save_dict
    hashers.CanonicalizingPickler.dispatch[dict] = save_dict
