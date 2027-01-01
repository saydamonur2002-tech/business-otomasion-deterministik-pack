import functions_framework


@functions_framework.http
def total_power(request):
    return {'watts_sum': sum(item['power_w'] for item in request.get_json())}
