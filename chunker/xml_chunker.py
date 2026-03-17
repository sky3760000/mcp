import pandas as pd
from lxml import etree
from typing import Iterator
from .base import BaseChunker


class XMLChunker(BaseChunker):
    """
    Streams a flat XML file where each child of the root is a record.
    e.g.  <records><record><id>1</id>...</record></records>
    """

    def _record_tag(self) -> str:
        """Detect the repeated child tag of the root."""
        ctx = etree.iterparse(self.path, events=("start",))
        root_tag = None
        for event, elem in ctx:
            if root_tag is None:
                root_tag = elem.tag
            else:
                return elem.tag
        return "record"

    def _elem_to_dict(self, elem) -> dict:
        d = {}
        for child in elem:
            tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
            d[tag] = child.text
        if not d:  # attributes only
            d = dict(elem.attrib)
        return d

    def metadata(self) -> dict:
        record_tag = self._record_tag()
        sample: list[dict] = []
        ctx = etree.iterparse(self.path, events=("end",), tag=record_tag)
        for _, elem in ctx:
            sample.append(self._elem_to_dict(elem))
            elem.clear()
            if len(sample) >= 3:
                break
        columns = list(sample[0].keys()) if sample else []
        return {"columns": columns, "estimated_rows": None, "sample": sample, "record_tag": record_tag}

    def chunks(self) -> Iterator[pd.DataFrame]:
        record_tag = self._record_tag()
        batch: list[dict] = []
        ctx = etree.iterparse(self.path, events=("end",), tag=record_tag)
        for _, elem in ctx:
            batch.append(self._elem_to_dict(elem))
            elem.clear()
            if len(batch) >= self.chunk_size:
                yield pd.DataFrame(batch)
                batch = []
        if batch:
            yield pd.DataFrame(batch)
