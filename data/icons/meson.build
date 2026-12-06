if get_option('profile') == 'development'
	icon_source = 'org.gnome.gitlab.somas.Apostrophe.Devel.svg'
elif get_option('profile') == 'apostrophium'
	icon_source = 'io.github.dennisguim.Apostrophium.svg'
else
	icon_source = 'org.gnome.gitlab.somas.Apostrophe.svg'
endif

install_data(
	icon_source,
	install_dir: datadir / 'icons' / 'hicolor' / 'scalable' / 'apps',
	rename: '@0@.svg'.format(application_id)
)

install_data(
	'org.gnome.gitlab.somas.Apostrophe-symbolic.svg',
	install_dir: datadir / 'icons' / 'hicolor' / 'symbolic' / 'apps',
	rename: '@0@-symbolic.svg'.format(application_id)
)
