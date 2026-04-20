"""Drop-in replacement for collections.OrderedDict by Raymond Hettinger

http://code.activestate.com/recipes/576693/

Enhanced with Python 3 compatibility and dict merge operators (PEP 584).

"""
import sys

_PY3 = sys.version_info[0] >= 3

if not _PY3:
    from UserDict import DictMixin
    _dictmixin_base = DictMixin
else:
    _dictmixin_base = object


class OrderedDict(dict, _dictmixin_base):
    # Signal to the encoder that key ordering should be preserved
    # even when sort_keys=True is requested, since the caller
    # explicitly chose an ordered container.
    _preserve_order = True

    def __init__(self, *args, **kwds):
        if len(args) > 1:
            raise TypeError('expected at most 1 arguments, got %d' % len(args))
        try:
            self.__end
        except AttributeError:
            self.clear()
        self.update(*args, **kwds)

    def clear(self):
        self.__end = end = []
        end += [None, end, end]         # sentinel node for doubly linked list
        self.__map = {}                 # key --> [key, prev, next]
        dict.clear(self)

    def __setitem__(self, key, value):
        if key not in self:
            end = self.__end
            curr = end[1]
            curr[2] = end[1] = self.__map[key] = [key, curr, end]
        dict.__setitem__(self, key, value)

    def __delitem__(self, key):
        dict.__delitem__(self, key)
        key, prev, next = self.__map.pop(key)
        prev[2] = next
        next[1] = prev

    def __iter__(self):
        end = self.__end
        curr = end[2]
        while curr is not end:
            yield curr[0]
            curr = curr[2]

    def __reversed__(self):
        end = self.__end
        curr = end[1]
        while curr is not end:
            yield curr[0]
            curr = curr[1]

    def popitem(self, last=True):
        if not self:
            raise KeyError('dictionary is empty')
        if _PY3:
            key = next(reversed(self)) if last else next(iter(self))
        else:
            key = reversed(self).next() if last else iter(self).next()
        value = self.pop(key)
        return key, value

    def __reduce__(self):
        items = [[k, self[k]] for k in self]
        tmp = self.__map, self.__end
        del self.__map, self.__end
        inst_dict = vars(self).copy()
        self.__map, self.__end = tmp
        if inst_dict:
            return (self.__class__, (items,), inst_dict)
        return self.__class__, (items,)

    def keys(self):
        return list(self)

    def values(self):
        return [self[key] for key in self]

    def items(self):
        return [(key, self[key]) for key in self]

    def setdefault(self, key, default=None):
        if key not in self:
            self[key] = default
        return self[key]

    def update(self, other=(), **kwds):
        if isinstance(other, dict):
            for key in other:
                self[key] = other[key]
        elif hasattr(other, 'keys'):
            for key in other.keys():
                self[key] = other[key]
        else:
            for key, value in other:
                self[key] = value
        for key in kwds:
            self[key] = kwds[key]

    def pop(self, key, *args):
        if key in self:
            value = self[key]
            del self[key]
            return value
        elif args:
            return args[0]
        raise KeyError(key)

    if not _PY3:
        setdefault = _dictmixin_base.setdefault
        update = _dictmixin_base.update
        pop = _dictmixin_base.pop
        values = _dictmixin_base.values
        items = _dictmixin_base.items
        iterkeys = _dictmixin_base.iterkeys
        itervalues = _dictmixin_base.itervalues
        iteritems = _dictmixin_base.iteritems

    def __repr__(self):
        if not self:
            return '%s()' % (self.__class__.__name__,)
        return '%s(%r)' % (self.__class__.__name__, self.items())

    def copy(self):
        return self.__class__(self)

    @classmethod
    def fromkeys(cls, iterable, value=None):
        d = cls()
        for key in iterable:
            d[key] = value
        return d

    def __eq__(self, other):
        if isinstance(other, OrderedDict):
            if len(self) != len(other):
                return False
            return all(p == q for p, q in
                       zip(self.items(), other.items()))
        return dict.__eq__(self, other)

    def __ne__(self, other):
        return not self == other

    def move_to_end(self, key, last=True):
        """Move an existing key to either end of the ordered dict.

        The item is moved to the right end if *last* is true (the
        default) or to the beginning if *last* is false.

        Raises KeyError if the key does not exist.
        """
        if key not in self:
            raise KeyError(key)
        node = self.__map[key]
        # Unlink node from current position
        node_key, prev, next_ = node
        prev[2] = next_
        next_[1] = prev
        end = self.__end
        if last:
            # Insert before the sentinel (at the end)
            curr = end[1]
            curr[2] = end[1] = self.__map[key] = [key, curr, end]
        else:
            # Insert after the sentinel (at the beginning)
            curr = end[2]
            end[2] = curr[1] = self.__map[key] = [key, end, curr]

    # PEP 584: dict merge operators (Python 3.9+)
    def __or__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        result = self.copy()
        result.update(other)
        return result

    def __ror__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        result = self.__class__(other)
        result.update(self)
        return result

    def __ior__(self, other):
        self.update(other)
        return self
