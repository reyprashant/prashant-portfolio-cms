from django.urls import path

from . import views

app_name = 'api'

urlpatterns = [
    path('content/', views.content, name='content'),
    path('posts/', views.posts, name='posts'),
    path('posts/<slug:slug>/', views.post, name='post'),
    path('contact/', views.contact, name='contact'),
    path('health/', views.health, name='health'),
]
