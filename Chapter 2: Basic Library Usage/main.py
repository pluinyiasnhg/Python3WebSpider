"""
要完成的目标有：
- 利用requests爬取这个站点每一页的电影列表，顺着列表再爬取每个电影的详情页；
- 用正则表达式提取每部电影的名称、封面、类别、上映时间、评分、剧情简介等内容；
- 把以上爬取的内容保存为JSON文本文件；
- 使用多进程实现爬取的加速。
"""

import requests
import logging
import re
from urllib.parse import urljoin
import json
from os import makedirs
from os.path import exists
import multiprocessing

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s: %(message)s')

BASE_URL = 'https://ssr1.scrape.center'
TOTAL_PAGE = 10

def scrape_page(url):
    """
    根据url爬取页面
    :param url: 爬取页面的url
    :return: 页面的HTML代码
    """
    logging.info('scraping %s...', url)
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return response.text
        logging.error('get invalid code %s while scraping %s',
                      response.status_code, url)
    except requests.RequestException as e:
        # exc_info参数设置为True，可以打印出Traceback错误堆栈信息。
        logging.error('error occurred while scraping %s', url, exc_info=True)

def scrape_index(page):
    """
    封装了scrape_page方法的列表页爬取方法
    :param page: 列表页的页码
    :return: 页面的HTML代码
    """
    index_url = f'{BASE_URL}/page/{page}'
    return scrape_page(index_url)

def parse_index(html):
    """
    解析列表页，并得到每部电影的详情页的URL，
    :param html: 列表页的HTML代码
    :return: 列表页中每部电影的详情页URL
    """
    # 匹配：<a data-v-7f856186="" href="/detail/1" class="name">
    pattern = re.compile(r'<a.*?href="(.*?)".*?class="name">')
    items = re.findall(pattern, html)  # ['/detail/1', '/detail/2', ..., '/detail/10']
    if not items:
        return []
    for item in items:
        detail_url = urljoin(BASE_URL, item)
        logging.info('get detail url %s', detail_url)
        yield detail_url

def scrape_detail(url):
    """
    根据url爬取详情页面
    :param url: 爬取详情页面的url
    :return: 详情页面的HTML代码
    """
    return scrape_page(url)

def parse_detail(html):
    """
    解析（电影）详情页，并得到该电影的封面、名称、类别、上映时间、评分、剧情简介
    :param html: 详情页的HTML代码
    :return: 包含封面、名称、类别、上映时间、评分、剧情简介的字典
    """
    # 封面：是一个 img 节点，其 class 属性为 cover。img 节点的外侧是 class 为 item 的节点
    cover_pattern = re.compile(r'class="item.*?<img.*?src="(.*?)".*?class="cover">', re.S)
    cover = match.group(1) if (match := re.search(cover_pattern, html)) else None
    # 名称：是一个 h2 节点，其内容是电影名称。
    name_pattern = re.compile(r'<h2.*?class="m-b-sm">(.*?)</h2>')
    name = match.group(1) if (match := re.search(name_pattern, html)) else None
    # 类别：是 span 节点，其内容是电影类别。span 节点的外侧是 class 为 category 的 button 节点
    categories_pattern = re.compile(r'<button.*?class=".*?category.*?<span>(.*?)</span>', re.S)
    categories = match if (match := re.findall(categories_pattern, html)) else []
    # 上映时间：是 span 节点，其内容包含上映时间，外侧是 class 为 info 的 div 节点。另外提取结果中还多了“上映”二字，我们可以用正则表达式把日期提取出来。
    published_at_pattern = re.compile(r'(\d{4}-\d{2}-\d{2})\s?上映')
    published_at = match.group(1) if (match := re.search(published_at_pattern, html)) else None
    # 评分：是一个 p 节点，其内容是电影评分。p 节点的 class 属性为 score。
    score_pattern = re.compile(r'<p.*?class="score.*?>(.*?)</p>', re.S)
    score = float(match.group(1).strip()) if (match := re.search(score_pattern, html)) else None
    # 剧情简介：是一个 p 节点，其内容是剧情简介，其外侧是 class 为 drama 的 div 节点。
    drama_pattern = re.compile(r'class="drama".*?<p.*?>(.*?)</p>', re.S)
    drama = match.group(1).strip() if (match := re.search(drama_pattern, html)) else None

    return {
        'cover': cover,
        'name': name,
        'categories': categories,
        'published_at': published_at,
        'score': score,
        'drama': drama
    }

RESULT_DIR = 'results'
exists(RESULT_DIR) or makedirs(RESULT_DIR)

def save_data(data):
    """
    数据保存：将dict数据保存成json文本格式
    :param data: dict格式数据
    :return:
    """
    name = data.get('name')
    data_path = f'{RESULT_DIR}/{name}.json'
    json.dump(data, open(data_path, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

def main(page):
    # 索引页获取和解析
    index_html = scrape_index(page)
    detail_urls = parse_index(index_html)
    # 详情页获取和解析
    for detail_url in detail_urls:
        detail_html = scrape_detail(detail_url)
        data = parse_detail(detail_html)
        logging.info('get detail data %s', data)
        # 保存数据
        logging.info('saving data to json file')
        save_data(data)
        logging.info('data saved successfully')

if __name__ == '__main__':
    # 多进程加速爬取
    # 一共有10页详情页，且这10页内容互不干扰，因此我们可以一页开一个进程来爬取。
    pool = multiprocessing.Pool()
    pages = range(1, TOTAL_PAGE + 1)
    pool.map(main, pages)
    pool.close()
    pool.join()
