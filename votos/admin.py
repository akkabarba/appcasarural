from django.contrib import admin
from .models import Participant, Vote, Result

admin.site.register(Participant)
admin.site.register(Vote)
admin.site.register(Result)
