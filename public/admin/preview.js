// Live preview in the editor that looks like the real article page.
(function () {
  if (!window.CMS) return;
  const { CMS, h, createClass } = window;

  const formatDate = (value) => {
    if (!value) return '';
    const d = new Date(value);
    return isNaN(d) ? String(value) : d.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });
  };

  const ArticlePreview = createClass({
    render() {
      const { entry, widgetFor, getAsset } = this.props;
      const get = (k) => entry.getIn(['data', k]);
      const raw = get('category');
      const categories = raw && raw.toJS ? raw.toJS() : raw ? [].concat(raw) : [];
      const categoryText = categories.length ? categories.join(' · ') : 'No category';
      const body = String(get('body') || '');
      const cover = get('coverImage');
      // Same rule as the site: if the article opens with its own picture, the cover isn't repeated.
      const showCover = cover && !/^\s*!\[/.test(body);
      const coverSrc = showCover ? String(getAsset(cover)) : null;

      return h('article', { className: 'gz' },
        h('p', { className: 'gz-note' }, 'Preview: roughly how this will look on the site'),
        h('header', { className: 'gz-head' },
          get('draft') ? h('span', { className: 'gz-draft' }, 'Draft (not on the site yet)') : null,
          h('p', { className: 'gz-kicker' }, categoryText),
          h('h1', {}, get('title') || 'Untitled article'),
          get('excerpt') ? h('p', { className: 'gz-excerpt' }, get('excerpt')) : null,
          h('p', { className: 'gz-byline' }, 'By ', h('strong', {}, get('author') || 'JWMS Newspaper Club'), ' · ', formatDate(get('pubDate'))),
        ),
        coverSrc ? h('img', { className: 'gz-cover', src: coverSrc, alt: '' }) : null,
        h('div', { className: 'gz-body' }, widgetFor('body')),
        h('footer', { className: 'gz-foot' }, 'Filed under ', h('strong', {}, categories.join(', ') || '—'), '.'),
      );
    },
  });

  CMS.registerPreviewStyle('preview.css');
  CMS.registerPreviewTemplate('articles', ArticlePreview);
  CMS.registerPreviewTemplate('archive', ArticlePreview);
})();
