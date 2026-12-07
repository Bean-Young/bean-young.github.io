"""Bounded public-profile retrieval; no scholarly internal retry/proxy loop."""
import re
from html.parser import HTMLParser
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class Element:
    def __init__(self, tag='', attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    def text(self):
        return ''.join(c if isinstance(c, str) else c.text() for c in self.children)

    def find_all(self, *, element_id=None, css_class=None, tag=None):
        result = []
        for c in self.children:
            if isinstance(c, str):
                continue
            if ((element_id is None or c.attrs.get('id') == element_id)
                    and (css_class is None or css_class in c.attrs.get('class', '').split())
                    and (tag is None or c.tag == tag)):
                result.append(c)
            result.extend(c.find_all(element_id=element_id, css_class=css_class, tag=tag))
        return result


class ProfileParser(HTMLParser):
    VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Element()
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Element(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def number(text):
    value = text.strip().replace(',', '').replace('\u00a0', '').replace(' ', '')
    if not re.fullmatch(r'\d+', value):
        raise ValueError('Invalid Scholar count.')
    return int(value)


def parse_profile(html, author_id):
    parser = ProfileParser()
    parser.feed(html)
    root = parser.root
    names, tables = root.find_all(element_id='gsc_prf_in'), root.find_all(element_id='gsc_rsb_st')
    if not names or not names[0].text().strip() or not tables:
        raise ValueError('No Scholar profile found: blocked, challenge, or changed markup.')
    rows = [r.find_all(css_class='gsc_rsb_std') for r in tables[0].find_all(tag='tr')]
    rows = [r for r in rows if len(r) >= 2]
    if len(rows) < 3:
        raise ValueError('Incomplete Scholar statistics.')
    author = {'scholar_id': author_id, 'name': names[0].text().strip(),
              'source': 'Google Scholar public profile', 'publications': {}}
    for key, cells in zip(('citedby', 'hindex', 'i10index'), rows):
        author[key], author[key + '5y'] = number(cells[0].text()), number(cells[1].text())
    for row in root.find_all(css_class='gsc_a_tr'):
        titles, counts = row.find_all(css_class='gsc_a_at'), row.find_all(css_class='gsc_a_ac')
        if not titles or not counts:
            raise ValueError('Incomplete Scholar publication row.')
        title = titles[0].text().strip()
        count = number(counts[0].text()) if counts[0].text().strip() else 0
        author['publications'][title] = {'bib': {'title': title}, 'num_citations': count}
    buttons = root.find_all(element_id='gsc_bpf_more')
    author['publications_complete'] = not buttons or 'disabled' in buttons[0].attrs
    return author


def fetch_profile(author_id, opener=urlopen):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', author_id):
        raise ValueError('Invalid Scholar ID.')
    params = urlencode({'user': author_id, 'hl': 'en', 'cstart': 0, 'pagesize': 100})
    request = Request('https://scholar.google.com/citations?' + params,
                      headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'en-US,en;q=0.9'})
    with opener(request, timeout=25) as response:
        return parse_profile(response.read().decode('utf-8'), author_id)
