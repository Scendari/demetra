from allauth.account.decorators import secure_admin_login
from django.contrib import admin
from django.urls import include, path

from core import sso
from core.api import api

# La connexion à l'administration passe par la page de connexion du site : elle hérite de son freinage des
# connexions ratées (la page de connexion propre à l'administration n'en a pas).
admin.site.login = secure_admin_login(admin.site.login)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("comptes/sso/", sso.start, name="sso_start"),
    path("comptes/sso/retour/", sso.callback, name="sso_callback"),
    path("comptes/", include("allauth.urls")),
    path("api/v1/", api.urls),
    path("", include("core.urls")),
]
