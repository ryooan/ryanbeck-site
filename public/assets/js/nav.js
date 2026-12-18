/* marks the current page in the top nav */
(function () {
  /* Compare without ".html": the canonical URLs are /projects, /blog,
     /about, while the nav links are written projects.html. */
  var bare = function (s) { return s.replace(/\.html$/, ''); };
  var here = bare(location.pathname.split('/').pop() || 'index');
  document.querySelectorAll('.nav a').forEach(function (a) {
    var href = bare((a.getAttribute('href') || '').split('/').pop() || 'index');
    if (href === here) a.setAttribute('aria-current', 'page');
  });
})();
