from django.contrib import admin
from django.urls import path
from django.shortcuts import render
from django import forms
from django.http import FileResponse
import io
from reportlab.pdfgen import canvas
from dashboard.models import CRDataUpload

admin.site.register(CRDataUpload)
# Upload form (only shown in admin panel)
