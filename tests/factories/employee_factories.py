from django.contrib.auth.models import User
from factory.django import DjangoModelFactory
from factory import Faker, SubFactory
import factory

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User
    
    username = Faker('user_name')
    first_name = Faker('first_name')
    last_name = Faker('last_name')
    email = Faker('email')
    password = factory.PostGenerationMethodCall('set_password', 'testpass123')

# Add more factories as needed
