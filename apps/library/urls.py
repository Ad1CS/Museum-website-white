from django.urls import path
from django.views.generic import RedirectView
from . import views
app_name = 'library'
urlpatterns = [
    path('', views.LibraryHomeView.as_view(), name='home'),
    path('<int:pk>', RedirectView.as_view(pattern_name='library:detail', permanent=True, query_string=True)),
    path('<int:pk>/', views.LibraryDetailView.as_view(), name='detail'),
]
