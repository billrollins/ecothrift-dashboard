"""Retail V2 (owner 2026-12-24): the pick for each product that needs attention. What needs attention itself is never
stored: ``services/attention.py`` works it out."""
from __future__ import annotations

from django.db import models


class Pick(models.Model):
    """What the store would do with one product at one Price: THE BINS or a new Price, and why (``services/choose.py``).
    A new Price makes a new row, so an old one never answers for it."""

    BINS = 'bins'
    PRICE = 'price'
    ACTION_CHOICES = [(BINS, 'THE BINS'), (PRICE, 'New Price')]
    AI = 'ai'
    RULE = 'rule'
    SOURCE_CHOICES = [(AI, 'AI'), (RULE, 'Rule')]

    product = models.ForeignKey('inventory.Product', on_delete=models.CASCADE, related_name='retail_picks')
    price = models.DecimalField(max_digits=10, decimal_places=2, help_text='The Price it was picked at.')
    action = models.CharField(max_length=5, choices=ACTION_CHOICES)
    new_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                                    help_text='The new Price, also on a THE BINS pick; empty when no lower Price is possible.')
    why = models.CharField(max_length=80, blank=True, default='')
    source = models.CharField(max_length=4, choices=SOURCE_CHOICES)
    model = models.CharField(max_length=160, blank=True, default='', help_text='The AI model that answered.')
    facts = models.JSONField(default=dict, blank=True, help_text='What the pick was made from.')
    picked_on = models.DateField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['product', 'price'], name='retail_pick_once')]

    def __str__(self):
        return f'{self.product_id} at {self.price}: {self.action} ({self.source})'
